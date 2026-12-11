"""Node-graph CSE and Multiply Add tests without a Blender installation."""
import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[1]/'simplify'/'shader_math.py'
spec=importlib.util.spec_from_file_location('simplify_shader_math',p)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Socket:
    next_id=1
    def __init__(self):
        self.default_value=None
        self.uid=Socket.next_id
        Socket.next_id+=1
    def as_pointer(self):
        return self.uid


class Node:
    def __init__(self, kind):
        self.kind=kind
        self.inputs=[Socket() for i in range(3)]
        self.outputs=[Socket()]
        self.operation=None
        self.label=''


class Nodes(list):
    def new(self, kind):
        n=Node(kind)
        self.append(n)
        return n


class Links(list):
    def new(self, source, target):
        self.append((source, target))


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.nodes=Nodes()
        self.links=Links()
        self.g=m.MathGraph(self.nodes,self.links)

    def test_share_exact_identical_expression(self):
        a,b=Socket(),Socket()
        out=self.g.operation('MULTIPLY',a,b)
        self.assertIs(out,self.g.operation('MULTIPLY',a,b))
        self.assertEqual(len(self.nodes),1)
        self.assertEqual(self.g.cache_hits,1)

    def test_does_not_commute_or_reorder_inputs(self):
        a,b=Socket(),Socket()
        ab=self.g.operation('SUBTRACT',a,b)
        ba=self.g.operation('SUBTRACT',b,a)
        self.assertIsNot(ab,ba)
        self.assertEqual(len(self.nodes),2)

    def test_different_numeric_constants_do_not_alias(self):
        a=Socket()
        self.assertIsNot(self.g.operation('MULTIPLY',a,1),
                         self.g.operation('MULTIPLY',a,2))
        self.assertIsNot(self.g.operation('ADD',a,1),
                         self.g.operation('MULTIPLY',a,1))

    def test_labeled_nodes_remain_distinct(self):
        a=Socket()
        self.g.operation('SIGN',a,label='Debug A')
        self.g.operation('SIGN',a,label='Debug B')
        self.assertEqual(len(self.nodes),2)
        self.assertEqual(self.g.cache_hits,0)

    def test_multiply_add_uses_one_three_input_node(self):
        a,b=Socket(),Socket()
        out=self.g.multiply_add(a,b,0.5)
        self.assertIs(out,self.g.multiply_add(a,b,0.5))
        self.assertEqual(len(self.nodes),1)
        self.assertEqual(self.nodes[0].operation,'MULTIPLY_ADD')
        self.assertIs(self.links[0][0],a)
        self.assertIs(self.links[1][0],b)
        self.assertEqual(self.nodes[0].inputs[2].default_value,0.5)


if __name__=='__main__':
    unittest.main()
