"""Query cost limit (B9). Depth is limited by strawberry's QueryDepthLimiter; cost is ours.

Cost approximates the number of objects a query can return: every object-typed field costs 1,
times the size of the list it sits in. A paginated field multiplies its children by `first`
(literal or variable); an unpaginated list (`lines`) multiplies by an estimate.
"""

from __future__ import annotations

from collections.abc import Iterator

from graphql import (
    ExecutionResult,
    FieldNode,
    FragmentDefinitionNode,
    FragmentSpreadNode,
    GraphQLError,
    InlineFragmentNode,
    IntValueNode,
    OperationDefinitionNode,
    SelectionSetNode,
    VariableNode,
)
from strawberry.extensions import SchemaExtension

PAGINATED_DEFAULT = 50
LIST_ESTIMATES = {"lines": 5}
WRAPPERS = {"edges", "node", "pageInfo"}  # connection plumbing, not extra objects


def _first(field: FieldNode, variables: dict) -> int | None:
    for arg in field.arguments or ():
        if arg.name.value != "first":
            continue
        if isinstance(arg.value, IntValueNode):
            return int(arg.value.value)
        if isinstance(arg.value, VariableNode):
            return int(variables.get(arg.value.name.value) or PAGINATED_DEFAULT)
    return None


class _Cost:
    def __init__(self, fragments: dict[str, FragmentDefinitionNode], variables: dict):
        self.fragments = fragments
        self.variables = variables

    def fields(self, selection_set: SelectionSetNode | None) -> Iterator[FieldNode]:
        for sel in selection_set.selections if selection_set else ():
            if isinstance(sel, FieldNode):
                yield sel
            elif isinstance(sel, InlineFragmentNode):
                yield from self.fields(sel.selection_set)
            elif isinstance(sel, FragmentSpreadNode) and sel.name.value in self.fragments:
                yield from self.fields(self.fragments[sel.name.value].selection_set)

    def of(self, selection_set: SelectionSetNode | None) -> int:
        total = 0
        for field in self.fields(selection_set):
            if field.selection_set is None:
                continue  # scalars are free; their object was already paid for
            children = self.of(field.selection_set)
            name = field.name.value
            if name in WRAPPERS:
                total += children
                continue
            first = _first(field, self.variables)
            if first is not None:
                total += 1 + first * children
            else:
                total += LIST_ESTIMATES.get(name, 1) * (1 + children)
        return total


def query_cost(document, variables: dict | None = None) -> int:
    fragments = {d.name.value: d for d in document.definitions if isinstance(d, FragmentDefinitionNode)}
    cost = _Cost(fragments, variables or {})
    return max((cost.of(d.selection_set) for d in document.definitions
                if isinstance(d, OperationDefinitionNode)), default=0)


class QueryCostLimiter(SchemaExtension):
    def __init__(self, *, max_cost: int):
        self.max_cost = max_cost

    def on_execute(self):
        ctx = self.execution_context
        if ctx.graphql_document is not None:
            cost = query_cost(ctx.graphql_document, ctx.variables)
            if cost > self.max_cost:
                ctx.result = ExecutionResult(data=None, errors=[
                    GraphQLError(f"Query cost {cost} exceeds the limit of {self.max_cost}.")])
        yield
