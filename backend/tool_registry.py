"""One contract for discovery, validation, permission checks and dispatch."""
from dataclasses import dataclass
from typing import Awaitable, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field


class EmptyInput(BaseModel):
    model_config = ConfigDict(extra='forbid')


class ReplyInput(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    source_ids: list[str] = Field(default_factory=list, max_length=50,
        description='答复引用的真实来源ID或已获取URL；只能选本任务sources/memory_sources/web_sources中的值，无资料可留空')


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: type[BaseModel]
    permission: Literal['read', 'confirm', 'execute', 'memory']
    handler: Callable[[dict, dict], Awaitable[object]]
    discoverable: bool = True

    def manifest(self):
        return {'name': self.name, 'description': self.description,
                'parameters': self.parameters.model_json_schema(), 'permission': self.permission,
                'discoverable': self.discoverable}


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec):
        if spec.name in self._tools:
            raise ValueError('工具名称重复：' + spec.name)
        if spec.permission not in ('read', 'confirm', 'execute', 'memory') or not spec.description.strip():
            raise ValueError('工具定义缺少描述或权限等级')
        self._tools[spec.name] = spec

    def get(self, name):
        if name not in self._tools:
            raise ValueError('未注册的工具：' + name)
        return self._tools[name]

    def catalog(self, *, internal=False):
        return [s.manifest() for s in self._tools.values() if internal or s.discoverable]

    def validate(self, name, arguments):
        return self.get(name).parameters.model_validate(arguments).model_dump(mode='json')

    def needs_approval(self, name):
        return self.get(name).permission in ('confirm', 'execute')

    def native_tools(self):
        result = []
        for spec in self._tools.values():
            if not spec.discoverable:
                continue
            schema = spec.parameters.model_json_schema()
            schema.setdefault('properties', {})['action_summary'] = {
                'type': 'string', 'description': '向用户说明本次行动的一句话，不包含内部思维过程'}
            schema['required'] = [*schema.get('required', []), 'action_summary']
            permission = {'read': '只读，自动执行', 'confirm': '修改或生成，逐次确认',
                          'execute': '本机代码执行，逐次确认', 'memory':'有来源的长期记忆，自动保存'}[spec.permission]
            result.append({'type': 'function', 'function': {'name': spec.name,
                'description': spec.description + '【权限：' + permission + '】', 'parameters': schema}})
        return result

    async def dispatch(self, task, name, arguments):
        # Approval is enforced by the runner before reaching this method.
        from . import server_mode
        server_mode.tool_allowed(task, name)
        if server_mode.enabled() and self.get(name).permission == 'execute':
            server_mode.local_only()
        return await self.get(name).handler(task, arguments)
