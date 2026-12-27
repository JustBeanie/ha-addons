"""Read automation and script configurations from Home Assistant's memory.

The REST endpoint the scan would otherwise use, ``config/<domain>/config/<id>``,
answers from the file: every request takes one lock, parses the whole of
``automations.yaml`` or ``scripts.yaml``, and returns a single entry. A full
scan therefore parses the file once per entity, inside Home Assistant, and
asking concurrently only makes the requests queue for that lock. With 225
entities in two 590 KB files that was over 40 seconds of Home Assistant's CPU.

``automation/config`` and ``script/config`` on the websocket API return the
configuration the running entity was built from, which costs a dictionary
lookup. One connection answers for every entity.

The two can differ: a file edited by hand and not yet reloaded, an entity that
failed to load. So this is a fast path and not a replacement -- check_ha accepts
it only as proof that a link is valid, and reads the file as before for every
other answer.

``websockets`` is imported inside the coroutine for the same reason as in
repairs_registry.py. Nothing here raises: an entity that is absent from the
result is one the caller has to read the slow way.
"""

import asyncio
import json
import logging


LOGGER = logging.getLogger("ha_docs.live_configs")

# For the whole exchange. Past this the REST path takes over, which has its own
# timeouts and progress reporting.
TIMEOUT = 30

# Requests on the wire at once. Home Assistant drops a client that lets too many
# replies queue up, so an instance with thousands of entities must not be asked
# for all of them in one burst.
WINDOW = 64

# One entity's configuration. The library's 1 MiB default is a limit somebody's
# generated script could reach, and it would cost the whole connection.
MAX_MESSAGE_BYTES = 16 * 1024 * 1024


async def _read(ws_url, token, entity_ids, found):
    import websockets

    async with websockets.connect(
        ws_url, ping_interval=20, ping_timeout=20, max_size=MAX_MESSAGE_BYTES
    ) as socket:
        await socket.recv()
        await socket.send(json.dumps({"type": "auth", "access_token": token}))
        if json.loads(await socket.recv()).get("type") != "auth_ok":
            raise RuntimeError("Home Assistant websocket authentication failed")
        for start in range(0, len(entity_ids), WINDOW):
            waiting = {}
            for message_id, entity_id in enumerate(entity_ids[start:start + WINDOW], start + 1):
                waiting[message_id] = entity_id
                await socket.send(json.dumps({
                    "id": message_id,
                    "type": f"{entity_id.split('.', 1)[0]}/config",
                    "entity_id": entity_id,
                }))
            while waiting:
                message = json.loads(await socket.recv())
                entity_id = waiting.pop(message.get("id"), None)
                if entity_id is None or not message.get("success"):
                    continue
                config = (message.get("result") or {}).get("config")
                if isinstance(config, dict):
                    found[entity_id] = config


def read_live_configs(ws_url, token, entity_ids, timeout=TIMEOUT):
    """entity id -> running configuration, for as many as could be read."""
    found = {}
    wanted = [entity_id for entity_id in entity_ids
              if entity_id.startswith(("automation.", "script."))]
    if not wanted:
        return found
    try:
        asyncio.run(asyncio.wait_for(_read(ws_url, token, wanted, found), timeout))
    # Broad on purpose, as in repairs_registry: whatever went wrong, the answer
    # is to read the rest through REST. What did arrive is still good.
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning(
            "[ha] Running configurations unavailable, reading from the config API instead: read=%d of %d error=%s",
            len(found), len(wanted), exc or type(exc).__name__,
        )
    return found
