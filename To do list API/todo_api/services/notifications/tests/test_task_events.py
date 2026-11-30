import asyncio
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from todo_api.database import Base
from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification
from todo_api.models.task import Tasks
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.tasks.task_assignment import TaskAssignment
from todo_api.schemas.tasks.task_status_update import TaskStatusUpdate
from todo_api.schemas.tasks.task_update import TaskUpdate
from todo_api.services.notifications import delivery_service, job_service
from todo_api.services.tasks import assignment_service, task_service
from todo_api.services.tasks.exceptions import (
    TaskAssignmentConflictError,
    TaskPermissionError,
)


class TaskNotificationTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory = TemporaryDirectory()
        database_path = Path(self.directory.name) / "notifications.db"
        self.engine = create_async_engine(
            f"sqlite+aiosqlite:///{database_path.as_posix()}"
        )
        self.sessions = async_sessionmaker(
            self.engine,
            expire_on_commit=False,
            autoflush=False,
        )

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        async with self.sessions() as database:
            self.users = {}

            for user_id in range(1, 6):
                user = User(
                    id=user_id,
                    username=f"test-user-{user_id}",
                    email=f"user-{user_id}@example.com",
                    password="unused-test-hash",
                    email_verified=True,
                    email_notifications=True,
                    in_app_notifications=True,
                    task_reminders=True,
                )
                database.add(user)
                self.users[user_id] = user

            await database.flush()
            database.add(Team(id=1, name="Test team", creator_id=2))
            await database.flush()

            database.add_all(
                TeamMembers(team_id=1, user_id=user_id)
                for user_id in (1, 2, 3, 5)
            )
            database.add(
                Tasks(
                    id=1,
                    Name="Prepare team report",
                    Description="Original description",
                    Status=False,
                    creator_id=1,
                    owner_id=1,
                    user_id=3,
                    team_id=1,
                )
            )
            await database.commit()

    async def asyncTearDown(self):
        await self.engine.dispose()
        self.directory.cleanup()

    async def _jobs(self, event_type=None):
        async with self.sessions() as database:
            statement = select(NotificationDelivery)

            if event_type is not None:
                statement = statement.where(
                    NotificationDelivery.event_type == event_type
                )

            return list((await database.scalars(statement)).all())

    async def _update_task(self, name="Review team report", actor_id=1):
        async with self.sessions() as database:
            return await task_service.update_task(
                database,
                1,
                self.users[actor_id],
                TaskUpdate(
                    Name=name,
                    Description="Original description",
                    Status=False,
                ),
            )

    async def _complete_task(self):
        async with self.sessions() as database:
            return await task_service.update_status(
                database,
                1,
                self.users[3],
                TaskStatusUpdate(Status=True),
            )

    async def _assign_task(self, assignee_id):
        async with self.sessions() as database:
            return await assignment_service.assign_task(
                database,
                1,
                self.users[1],
                TaskAssignment(team_id=1, assignee_id=assignee_id),
            )

    async def _claim_specific_job(self, job_id):
        token = "test-lock"
        now = int(datetime.now(timezone.utc).timestamp())

        async with self.sessions() as database:
            await database.execute(
                update(NotificationDelivery)
                .where(NotificationDelivery.id == job_id)
                .values(
                    status="processing",
                    lock_token=token,
                    locked_until=now + 600,
                    attempts=1,
                )
            )
            await database.commit()

        return token

    async def _deliver(self, job_id, token):
        with (
            patch.object(delivery_service, "async_session_factory", self.sessions),
            patch.object(job_service, "async_session_factory", self.sessions),
        ):
            await delivery_service.deliver_notification(job_id, token)

    async def test_assignment_notifies_new_assignee_on_both_channels(self):
        await self._assign_task(5)
        jobs = await self._jobs("task_assigned")

        self.assertEqual(len(jobs), 2)
        self.assertEqual({job.user_id for job in jobs}, {5})
        self.assertEqual({job.channel for job in jobs}, {"email", "in_app"})
        self.assertEqual(len({job.event_key for job in jobs}), 1)
        self.assertTrue(all(job.event_key.endswith(":user:5") for job in jobs))

    async def test_unchanged_assignment_does_not_queue_notifications(self):
        await self._assign_task(3)
        self.assertEqual(await self._jobs(), [])

    async def test_update_notifies_assignee_and_team_creator(self):
        await self._update_task()
        jobs = await self._jobs("task_updated")

        self.assertEqual(len(jobs), 4)
        self.assertEqual({job.user_id for job in jobs}, {2, 3})
        self.assertTrue(all(job.data["actor_id"] == 1 for job in jobs))
        self.assertTrue(all(job.data["changed_fields"] == ["Name"] for job in jobs))

    async def test_team_creator_update_notifies_creator_and_assignee(self):
        await self._update_task(actor_id=2)
        jobs = await self._jobs("task_updated")
        self.assertEqual({job.user_id for job in jobs}, {1, 3})

    async def test_repeated_identical_update_does_not_queue_again(self):
        await self._update_task()
        await self._update_task()
        self.assertEqual(len(await self._jobs()), 4)

        async with self.sessions() as database:
            task = await database.get(Tasks, 1)
            self.assertEqual(task.schedule_version, 1)

    async def test_completion_notifies_creator_and_team_creator_once(self):
        await self._complete_task()
        await self._complete_task()
        jobs = await self._jobs()

        self.assertEqual(len(jobs), 4)
        self.assertEqual({job.event_type for job in jobs}, {"task_completed"})
        self.assertEqual({job.user_id for job in jobs}, {1, 2})

    async def test_completion_through_general_update_uses_completion_event(self):
        async with self.sessions() as database:
            await task_service.update_task(
                database,
                1,
                self.users[1],
                TaskUpdate(
                    Name="Review team report",
                    Description="Original description",
                    Status=True,
                ),
            )

        jobs = await self._jobs()
        self.assertEqual(len(jobs), 4)
        self.assertEqual({job.event_type for job in jobs}, {"task_completed"})
        self.assertTrue(all("Name" in job.data["changed_fields"] for job in jobs))

    async def test_changing_back_to_unfinished_remains_allowed(self):
        await self._complete_task()

        async with self.sessions() as database:
            task = await task_service.update_status(
                database,
                1,
                self.users[1],
                TaskStatusUpdate(Status=False),
            )
            self.assertFalse(task.Status)

        self.assertEqual(len(await self._jobs("task_updated")), 4)

    async def test_recipient_roles_are_deduplicated(self):
        async with self.sessions() as database:
            await database.execute(
                update(Team).where(Team.id == 1).values(creator_id=1)
            )
            await database.commit()

        await self._complete_task()
        jobs = await self._jobs("task_completed")
        self.assertEqual(len(jobs), 2)
        self.assertEqual({job.user_id for job in jobs}, {1})

    async def test_ordinary_assignee_cannot_edit_task_details(self):
        with self.assertRaises(TaskPermissionError):
            await self._update_task(actor_id=3)

        self.assertEqual(await self._jobs(), [])

    async def test_queue_failure_rolls_back_task_change(self):
        with patch(
            "todo_api.services.tasks.task_service.save_task_with_reminders."
            "queue_task_change_notifications",
            AsyncMock(side_effect=RuntimeError("Test queue failure")),
        ):
            with self.assertRaises(RuntimeError):
                await self._update_task()

        async with self.sessions() as database:
            task = await database.get(Tasks, 1)
            self.assertEqual(task.Name, "Prepare team report")
            self.assertEqual(task.schedule_version, 0)

        self.assertEqual(await self._jobs(), [])

    async def test_stale_concurrent_completion_does_not_queue_twice(self):
        async with self.sessions() as first, self.sessions() as second:
            first_snapshot = await first.get(Tasks, 1)
            second_snapshot = await second.get(Tasks, 1)
            self.assertEqual(first_snapshot.schedule_version, second_snapshot.schedule_version)

            await task_service.update_status(
                first, 1, self.users[3], TaskStatusUpdate(Status=True)
            )

            with self.assertRaises(TaskAssignmentConflictError):
                await task_service.update_status(
                    second, 1, self.users[3], TaskStatusUpdate(Status=True)
                )

        self.assertEqual(len(await self._jobs("task_completed")), 4)

    async def test_event_delivers_when_task_reminders_are_disabled(self):
        await self._update_task()

        async with self.sessions() as database:
            await database.execute(
                update(User).where(User.id == 3).values(task_reminders=False)
            )
            await database.commit()

        job = next(
            job for job in await self._jobs("task_updated")
            if job.user_id == 3 and job.channel == "in_app"
        )
        token = await self._claim_specific_job(job.id)
        await self._deliver(job.id, token)
        await self._deliver(job.id, token)

        async with self.sessions() as database:
            count = await database.scalar(
                select(func.count()).select_from(Notification)
            )
            self.assertEqual(count, 1)
            delivery = await database.get(NotificationDelivery, job.id)
            self.assertEqual(delivery.status, "completed")

    async def test_completion_event_delivers_for_completed_task(self):
        await self._complete_task()
        job = next(
            job for job in await self._jobs("task_completed")
            if job.user_id == 1 and job.channel == "in_app"
        )
        token = await self._claim_specific_job(job.id)
        await self._deliver(job.id, token)

        async with self.sessions() as database:
            delivery = await database.get(NotificationDelivery, job.id)
            self.assertEqual(delivery.status, "completed")

    async def test_removed_team_member_does_not_receive_update(self):
        await self._update_task()
        job = next(
            job for job in await self._jobs("task_updated")
            if job.user_id == 3 and job.channel == "in_app"
        )

        async with self.sessions() as database:
            await database.execute(
                delete(TeamMembers).where(
                    TeamMembers.team_id == 1,
                    TeamMembers.user_id == 3,
                )
            )
            await database.commit()

        token = await self._claim_specific_job(job.id)
        await self._deliver(job.id, token)

        async with self.sessions() as database:
            delivery = await database.get(NotificationDelivery, job.id)
            self.assertEqual(delivery.status, "cancelled")
            self.assertEqual(
                await database.scalar(select(func.count()).select_from(Notification)),
                0,
            )

    async def test_outdated_assignment_is_cancelled(self):
        await self._assign_task(5)
        old_job = next(
            job for job in await self._jobs("task_assigned")
            if job.user_id == 5 and job.channel == "in_app"
        )
        await self._assign_task(3)
        token = await self._claim_specific_job(old_job.id)
        await self._deliver(old_job.id, token)

        async with self.sessions() as database:
            delivery = await database.get(NotificationDelivery, old_job.id)
            self.assertEqual(delivery.status, "cancelled")

    async def test_later_edit_does_not_cancel_valid_update_history(self):
        await self._update_task()
        first_job = next(
            job for job in await self._jobs("task_updated")
            if job.user_id == 3 and job.channel == "in_app"
        )
        await self._update_task(name="Submit team report")
        token = await self._claim_specific_job(first_job.id)
        await self._deliver(first_job.id, token)

        async with self.sessions() as database:
            delivery = await database.get(NotificationDelivery, first_job.id)
            self.assertEqual(delivery.status, "completed")

    async def test_email_is_mocked_and_success_is_recorded(self):
        await self._update_task()
        job = next(
            job for job in await self._jobs("task_updated")
            if job.user_id == 3 and job.channel == "email"
        )
        token = await self._claim_specific_job(job.id)

        with patch.object(delivery_service, "send_notification_email", AsyncMock()) as send:
            await self._deliver(job.id, token)
            send.assert_awaited_once_with(
                email="user-3@example.com",
                title="Task updated",
                body='The task "Review team report" was updated.',
            )

        async with self.sessions() as database:
            delivery = await database.get(NotificationDelivery, job.id)
            self.assertEqual(delivery.status, "completed")

    async def test_disabled_email_preference_prevents_sending(self):
        await self._update_task()
        job = next(
            job for job in await self._jobs("task_updated")
            if job.user_id == 3 and job.channel == "email"
        )

        async with self.sessions() as database:
            await database.execute(
                update(User).where(User.id == 3).values(email_notifications=False)
            )
            await database.commit()

        token = await self._claim_specific_job(job.id)

        with patch.object(delivery_service, "send_notification_email", AsyncMock()) as send:
            await self._deliver(job.id, token)
            send.assert_not_awaited()

        async with self.sessions() as database:
            delivery = await database.get(NotificationDelivery, job.id)
            self.assertEqual(delivery.status, "cancelled")

    async def test_workers_claim_different_jobs(self):
        await self._assign_task(5)

        with patch.object(job_service, "async_session_factory", self.sessions):
            first, second = await asyncio.gather(
                job_service.claim_delivery(),
                job_service.claim_delivery(),
            )
            self.assertIsNotNone(first)
            self.assertIsNotNone(second)
            self.assertNotEqual(first[0], second[0])
            self.assertIsNone(await job_service.claim_delivery())
