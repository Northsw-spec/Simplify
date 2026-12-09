"""Deterministic, reusable EEVEE-compatible shader Math node builder.

This module does not import bpy. It keeps graph construction independent of
texture capture and geometry, so node sharing can be unit tested with fakes.
Avoid reassociation, operand reordering, or approximate folding: a graph
optimization must not alter floating-point projection behavior.
"""


class MathGraph:
    """Share exact math subexpressions within one Blender material graph."""

    def __init__(self, nodes, links):
        self.nodes = nodes
        self.links = links
        self._cache = {}
        self.cache_hits = 0

    @staticmethod
    def _identity(value):
        if isinstance(value, (int, float)):
            return ('constant', float(value))
        return ('socket', value.as_pointer())

    def _make(self, operator, arguments, label=None):
        key = (operator, tuple(self._identity(v) for v in arguments))
        if label is None and key in self._cache:
            self.cache_hits += 1
            return self._cache[key]
        node = self.nodes.new('ShaderNodeMath')
        node.operation = operator
        if label is not None:
            node.label = label
        for index, value in enumerate(arguments):
            if isinstance(value, (int, float)):
                node.inputs[index].default_value = float(value)
            else:
                self.links.new(value, node.inputs[index])
        output = node.outputs[0]
        if label is None:
            self._cache[key] = output
        return output

    def operation(self, operator, a, b=None, label=None):
        """Unary/binary node, with optional human-readable label."""
        args = (a,) if b is None else (a, b)
        return self._make(operator, args, label)

    def multiply_add(self, a, b, c):
        """Use one ShaderNodeMath MULTIPLY_ADD for a*b+c (Blender 3.5 API)."""
        return self._make('MULTIPLY_ADD', (a, b, c))
