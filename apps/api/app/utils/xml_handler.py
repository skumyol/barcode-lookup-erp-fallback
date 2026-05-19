import typing

import xmltodict
from fastapi import Request
from pydantic import BaseModel


def _is_list_type(annotation: type) -> bool:
    """Check if a type annotation is a list type (including Optional[list[...]])."""
    origin = getattr(annotation, "__origin__", None)
    if origin is list:
        return True
    if origin is typing.Union:
        for arg in getattr(annotation, "__args__", ()):
            if arg is type(None):
                continue
            if getattr(arg, "__origin__", None) is list:
                return True
    return False


def _unwrap_root(data: dict) -> dict:
    """xmltodict wraps the parsed XML in the root element tag.
    If there is a single top-level key, unwrap it and return the inner dict."""
    if len(data) == 1:
        return next(iter(data.values()))
    return data


def _normalize_lists(data: dict, model_class: type[BaseModel]) -> dict:
    """Ensure list-type fields are actual lists (xmltodict returns a single dict for one item)."""
    normalized = dict(data)
    for name, field_info in model_class.model_fields.items():
        if name not in normalized:
            continue
        value = normalized[name]
        if _is_list_type(field_info.annotation):
            # xmltodict sometimes wraps list items in a singular wrapper dict,
            # e.g. {'modes': {'mode': ['a', 'b']}}. Try to unwrap that.
            if isinstance(value, dict) and len(value) == 1:
                inner = next(iter(value.values()))
                value = inner if isinstance(inner, list) else [inner]
                normalized[name] = value
            elif not isinstance(value, list):
                normalized[name] = [value]
    return normalized


def parse_xml_body(body: bytes | str, model_class: type[BaseModel]) -> BaseModel:
    """Parse XML request body into a Pydantic model instance."""
    text = body.decode("utf-8") if isinstance(body, bytes) else body
    parsed = xmltodict.parse(text)
    inner = _unwrap_root(parsed)
    normalized = _normalize_lists(inner, model_class)
    return model_class(**normalized)


def model_to_xml(model: BaseModel, root_tag: str | None = None) -> str:
    """Serialize a Pydantic model to an XML string."""
    tag = root_tag or model.__class__.__name__
    data = model.model_dump()
    return xmltodict.unparse({tag: data}, full_document=True, pretty=True)


async def parse_request(request: Request, model_class: type[BaseModel]) -> BaseModel:
    """Parse request body based on Content-Type header (XML or JSON)."""
    content_type = request.headers.get("content-type", "").lower()
    if "application/xml" in content_type or "text/xml" in content_type:
        body = await request.body()
        return parse_xml_body(body, model_class)
    # Default: JSON
    data = await request.json()
    return model_class(**data)
