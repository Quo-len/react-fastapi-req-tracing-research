"""Regression checks for editable, structured Word equations."""
import unittest
from docx.oxml.ns import qn
from sync_to_docx import MathConverter


class WordEquationTests(unittest.TestCase):
    def setUp(self):
        self.converter = MathConverter()

    def test_fraction_and_subscript_remain_structured(self):
        eq = self.converter.to_omml_element(r'F_1=\frac{2PR}{P+R}', display=True)
        self.assertEqual(eq.tag, qn('m:oMathPara'))
        for tag in ('m:oMath', 'm:f', 'm:num', 'm:den', 'm:sSub'):
            self.assertTrue(list(eq.iter(qn(tag))), tag)
        self.assertFalse(list(eq.iter(qn('w:drawing'))))

    def test_inline_font_and_size(self):
        eq = self.converter.to_omml_element(r'\alpha=0.6', font_size=12)
        self.assertEqual(eq.tag, qn('m:oMath'))
        for run in eq.iter(qn('m:r')):
            props = run.find(qn('w:rPr'))
            self.assertEqual(props.find(qn('w:rFonts')).get(qn('w:ascii')), 'Cambria Math')
            self.assertEqual(props.find(qn('w:sz')).get(qn('w:val')), '24')

    def test_missing_converter_cannot_silently_flatten_formula(self):
        self.converter.transform = None
        with self.assertRaises(RuntimeError):
            self.converter.to_omml_element('x=1')


if __name__ == '__main__':
    unittest.main()
