"""Read-only local adapter. Cache reference only, never observations or results."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from .pathology_overlay import compile_reference, Reference


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON member')
        result[key] = value
    return result


@lru_cache(maxsize=4)
def _compile_bytes(data: bytes) -> tuple[Reference, str]:
    return compile_reference(json.loads(data, object_pairs_hook=_unique_object)), sha256(data).hexdigest()


def load_reference(path: Path) -> tuple[Reference, str]:
    # Read exact bytes each time: no stale cache after a release change, even if
    # timestamp/size match. The bounded cache saves parsing and compilation.
    # Only the bundled synthetic fixture is supported by this adapter.
    with path.open('rb') as stream:
        data = stream.read(8 * 1024 * 1024 + 1)
    if len(data) > 8 * 1024 * 1024:
        raise ValueError('Synthetic reference exceeds adapter limit')
    return _compile_bytes(data)
