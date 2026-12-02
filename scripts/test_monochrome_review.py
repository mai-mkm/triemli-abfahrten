import unittest
from monochrome_review import achromatic, review_badge

class MonochromeTests(unittest.TestCase):
    def setUp(self):
        self.badge=dict(operator="Bernmobil",mode="tram",line="9",year=2026,background="#000000",status="candidate")
    def test_achromatic(self):
        for c in ("#000000","#FFFFFF","#808080","#10101C"):
            self.assertTrue(achromatic(c))
        for c in ("#CE3027","#10101D",None,"invalid"):
            self.assertFalse(achromatic(c))
    def test_missing_network(self):
        self.assertEqual(review_badge(self.badge,[])["status"],"monochrome_crosscheck_pending")
    def test_roles(self):
        stroke=dict(self.badge,role="network_line_stroke",background="#FF0000")
        badge=dict(self.badge,role="badge_background",background="#00FF00")
        r=review_badge(self.badge,[stroke,badge])
        self.assertEqual(r["background"],"#000000")
        self.assertEqual(r["network_stroke_candidates"],[stroke])
        self.assertEqual(r["network_badge_candidates"],[badge])
        self.assertEqual(r["status"],"network_crosscheck_review_required")
    def test_wrong_identity(self):
        for field,value in (("year",2027),("operator","VBZ"),("line","8"),("mode","bus")):
            self.assertEqual(review_badge(self.badge,[dict(self.badge,**{field:value})])["status"],"monochrome_crosscheck_pending")
    def test_validated_preserved(self):
        r=dict(self.badge,status="validated")
        self.assertEqual(review_badge(r,[]),r)
    def test_bernmobil_color_also_checked(self):
        self.assertEqual(review_badge(dict(self.badge,background="#FF0000"),[])["status"],"monochrome_crosscheck_pending")
if __name__=="__main__":
    unittest.main()
