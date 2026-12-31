import unittest
from doseanchor_core import build_audit_document, build_findings, build_summary, parse_csv_text, validate_headers, verify_audit_document

class CsvValidationTests(unittest.TestCase):
    def test_valid_headers(self):
        self.assertEqual(validate_headers(["medicine_name","strength","date","source"]), [])
    def test_headers_case_and_space_tolerant(self):
        self.assertEqual(validate_headers([" Medicine Name ","STRENGTH","Date","Source"]), [])
    def test_missing_column(self):
        self.assertTrue(any("date" in x for x in validate_headers(["medicine_name","strength","source"])))
    def test_duplicate_headers(self):
        self.assertTrue(any("Duplicate" in x for x in validate_headers(["medicine_name","strength","date","source"," source "])))
    def test_blank_header(self):
        self.assertTrue(any("blank" in x.lower() for x in validate_headers(["medicine_name","strength","date","source",""])))
    def test_empty_csv(self):
        with self.assertRaises(ValueError):
            parse_csv_text(" ")
    def test_parser_normalizes(self):
        headers, rows = parse_csv_text("Medicine Name,Strength,Date,Source\n Amlodipine , 5 mg ,2026-12-20, Home list \n")
        self.assertEqual(headers, ["medicine_name","strength","date","source"])
        self.assertEqual(rows[0]["medicine_name"], "Amlodipine")
        self.assertEqual(rows[0]["source"], "Home list")
    def test_parser_rejects_missing_column(self):
        with self.assertRaises(ValueError):
            parse_csv_text("medicine_name,strength,source\nA,5 mg,Home\n")

class ReviewLogicTests(unittest.TestCase):
    def test_blank_fields_flagged(self):
        rows = [{"medicine_name":"","strength":"","date":"","source":"Imported"}]
        self.assertEqual({x["type"] for x in build_findings(rows)}, {"missing_medicine_name","missing_strength","missing_date"})
    def test_exact_label_strength_difference(self):
        rows = [{"medicine_name":"Amlodipine","strength":"5 mg","date":"1","source":"Home"},
                {"medicine_name":"Amlodipine","strength":"10 mg","date":"2","source":"Discharge"}]
        self.assertEqual(sum(x["type"]=="strength_difference" for x in build_findings(rows)), 1)
    def test_label_case_and_spaces_ignored(self):
        rows = [{"medicine_name":" Amlodipine ","strength":"5 mg","date":"1","source":"Home"},
                {"medicine_name":"amlodipine","strength":"10 mg","date":"2","source":"Discharge"}]
        self.assertTrue(any(x["type"]=="strength_difference" for x in build_findings(rows)))
    def test_distinct_labels_not_matched(self):
        rows = [{"medicine_name":"Brand A","strength":"5 mg","date":"1","source":"Home"},
                {"medicine_name":"Ingredient A","strength":"10 mg","date":"2","source":"Discharge"}]
        self.assertFalse(any(x["type"]=="strength_difference" for x in build_findings(rows)))
    def test_same_strength_no_difference(self):
        rows = [{"medicine_name":"Metformin","strength":"500 mg","date":"1","source":"Home"},
                {"medicine_name":"Metformin","strength":"500 mg","date":"2","source":"Discharge"}]
        self.assertFalse(any(x["type"]=="strength_difference" for x in build_findings(rows)))
    def test_blank_strength_not_compared(self):
        rows = [{"medicine_name":"Cetirizine","strength":"","date":"1","source":"Home"},
                {"medicine_name":"Cetirizine","strength":"10 mg","date":"2","source":"Discharge"}]
        self.assertFalse(any(x["type"]=="strength_difference" for x in build_findings(rows)))
    def test_summary(self):
        rows = [{"medicine_name":"","strength":"","date":"","source":"X"}]
        summary = build_summary(rows, build_findings(rows))
        self.assertEqual(summary["records_reviewed"], 1)
        self.assertEqual(summary["missing_dates"], 1)
    def test_source_context(self):
        rows = [{"medicine_name":"","strength":"","date":"","source":"Ward list","_source_file":"ward.csv","_row_number":7}]
        f = build_findings(rows)[0]
        self.assertEqual(f["source"], "Ward list")
        self.assertEqual(f["source_file"], "ward.csv")
        self.assertEqual(f["row_number"], 7)

class AuditIntegrityTests(unittest.TestCase):
    def test_valid_audit(self):
        rows = [{"medicine_name":"A","strength":"5 mg","date":"1","source":"Home"}]
        self.assertTrue(verify_audit_document(build_audit_document(rows, build_findings(rows))))
    def test_payload_change_fails(self):
        rows = [{"medicine_name":"A","strength":"5 mg","date":"1","source":"Home"}]
        doc = build_audit_document(rows, build_findings(rows))
        doc["payload"]["summary"]["records_reviewed"] = 99
        self.assertFalse(verify_audit_document(doc))
    def test_digest_change_fails(self):
        rows = [{"medicine_name":"A","strength":"5 mg","date":"1","source":"Home"}]
        doc = build_audit_document(rows, build_findings(rows))
        doc["integrity"]["digest"] = "0" * 64
        self.assertFalse(verify_audit_document(doc))
    def test_wrong_structure_fails(self):
        self.assertFalse(verify_audit_document({"payload":[],"integrity":{}}))
    def test_non_dictionary_fails(self):
        self.assertFalse(verify_audit_document("not an audit"))
    def test_digest_is_valid_hex(self):
        digest = build_audit_document([],[])["integrity"]["digest"]
        self.assertEqual(len(digest),64)
        int(digest,16)

if __name__ == "__main__":
    unittest.main()
