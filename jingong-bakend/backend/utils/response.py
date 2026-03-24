from typing import Any, Dict


def success(data: Any = None, message: str = "success", code: int = 0) -> Dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "data": {} if data is None else data,
    }
