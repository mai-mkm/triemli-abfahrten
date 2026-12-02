import io
import unittest
import zipfile
from hrdf_color_probe import parse_linie, inspect_hrdf, parse_betrieb, fplan_candidates
from netex_color_probe import inspect_archive

class ColorProbeTests(unittest.TestCase):
    def test_hrdf_rgb_and_key(self):
        rows=parse_linie(["0000068 K ch:1:slnid:68","0000068 N T 68","0000068 B 236 97 159","0000068 F 255 255 255"])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["background_candidates"],["#EC619F"])
        self.assertEqual(rows[0]["foreground_candidates"],["#FFFFFF"])
        self.assertEqual(rows[0]["status"],"identity_and_validity_pending")
    def test_hrdf_conflict_and_invalid(self):
        rows=parse_linie(["0000068 B 0 0 0","0000068 B 255 255 255","0000068 F 256 0 0"])
        self.assertEqual(rows[0]["status"],"conflicting_properties")
        self.assertEqual(rows[0]["foreground_candidates"],[])
    def test_hrdf_archive(self):
        with zipfile.ZipFile(io.BytesIO(),"w") as z:
            z.writestr("data/LINIE","0000068 B 1 2 3")
            self.assertEqual(inspect_hrdf(z)[0]["background_candidates"],["#010203"])
    def test_netex_namespace_and_identity(self):
        with zipfile.ZipFile(io.BytesIO(),"w") as z:
            z.writestr("test.xml",'<Line xmlns="urn:test" id="line1"><Presentation><Colour>EC619F</Colour></Presentation></Line>')
            rows=inspect_archive(z)
            self.assertEqual(rows[0]["rgb"],"#EC619F")
            self.assertEqual(rows[0]["ancestor_ids"],["line1"])
            self.assertEqual(rows[0]["status"],"candidate_identity_and_role_pending")
    def test_operator_mapping(self):
        rows=parse_betrieb(['00001 K "A" L "Operator A" V "Operator A" N "ch:1:sboid:1"', '00001 : 000801'])
        self.assertEqual(rows["000801"][0]["sboid"],"ch:1:sboid:1")
    def test_explicit_line_reference(self):
        rows=fplan_candidates(["*Z 12345 000801","*G BUS","*L #0000068"],{"0000068"})
        self.assertEqual(rows["0000068"][0]["tu_code"],"000801")
        self.assertEqual(rows["0000068"][0]["mode_candidates"],["BUS"])
    def test_unrelated_line_not_assigned(self):
        self.assertEqual(fplan_candidates(["*Z 12345 000801","*L #0000069"],{"0000068"}),{})
if __name__=="__main__":
    unittest.main()
