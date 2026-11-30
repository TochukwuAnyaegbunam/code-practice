from asyncio import CancelledError, create_task, shield, to_thread
from collections.abc import Callable
from typing import Any

async def run_file_operation(
    operation: Callable[..., Any],
    *args: Any,
) -> Any:
    pending = create_task(to_thread(operation, *args))
    cancelled = False

    while not pending.done():
        try:
            await shield(pending)
        except CancelledError:
            cancelled = True

    result = pending.result()

    if cancelled:
        raise CancelledError()

    return result