import unittest
import tempfile
from pathlib import Path
import fitz
from color_validation import delta, roundtrip, pdf_checks, consensus

class ColorValidationTests(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(roundtrip("008DC5")["rendered_hex"],"008DC5")
        self.assertFalse(roundtrip("008DC5")["independent_reference"])
        self.assertEqual(roundtrip("bad")["status"],"invalid")
        self.assertEqual(roundtrip("")["status"],"missing")

    def test_consensus(self):
        self.assertTrue(consensus((0,141,197),(0,141,197),(0,141,197)))
        self.assertFalse(consensus((0,141,197),(0,141,196),(0,141,197)))
        self.assertFalse(consensus((0,141,197),None,(0,141,197)))

    def test_delta(self):
        self.assertAlmostEqual(delta((0,141,197),(0,141,197)),0)
        self.assertGreater(delta((0,141,197),(255,0,0)),5)

    def test_rendered_pdf_match_and_wrong_color(self):
        with fitz.open() as doc, tempfile.TemporaryDirectory() as temp:
            page=doc.new_page(width=200,height=100)
            bg=(0,141/255,197/255)
            page.draw_rect(fitz.Rect(20,20,65,50),color=None,fill=bg)
            page.insert_text((30,42),"14",fontsize=18,color=(1,1,1))
            span=page.get_text("dict")["blocks"][0]["lines"][0]["spans"][0]
            labels=[{"label":"14","bbox":span["bbox"],"text_rgb":"FFFFFF"}]
            fills=[{"bbox":[20,20,65,50],"rgb":"008DC5"}]
            matches=pdf_checks(page,labels,fills,Path(temp)/"match")
            self.assertEqual(len(matches),1)
            self.assertLessEqual(matches[0]["background_delta_e00"],2)
            self.assertTrue(Path(matches[0]["comparison"]).exists())
            fills[0]["rgb"]="FF0000"
            wrong=pdf_checks(page,labels,fills,Path(temp)/"wrong")
            self.assertEqual(wrong[0]["status"],"review_required")
            self.assertGreater(wrong[0]["background_delta_e00"],5)
            self.assertEqual(pdf_checks(page,labels,fills*2,Path(temp)/"ambiguous")[0]["reason"],"ambiguous_fill")
            self.assertEqual(len(wrong[0]["attempts"]),3)
            self.assertFalse(wrong[0]["attempts"][-1]["background"]["exact_consensus"])

if __name__=="__main__":
    unittest.main()
