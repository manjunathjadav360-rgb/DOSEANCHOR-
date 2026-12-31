import unittest

from doseanchor_core import (
    build_audit_document,
    build_findings,
    build_summary,
    parse_csv_text,
    validate_headers,
    verify_audit_document,
)


class CsvValidationTests(unittest.TestCase):
    def test_valid_headers(self):
        self.assertEqual(validate_headers(["case_ref", "medicine_name", "strength", "date", "source"]), [])

    def test_headers_case_and_space_tolerant(self):
        self.assertEqual(validate_headers([" Case Ref ", " Medicine Name ", "STRENGTH", "Date", "Source"]), [])

    def test_missing_column(self):
        self.assertTrue(any("case_ref" in x for x in validate_headers(["medicine_name", "strength", "date", "source"])))

    def test_duplicate_headers(self):
        self.assertTrue(any("Duplicate" in x for x in validate_headers(["case_ref", "medicine_name", "strength", "date", "source", " source "])))

    def test_blank_header(self):
        self.assertTrue(any("blank" in x.lower() for x in validate_headers(["case_ref", "medicine_name", "strength", "date", "source", ""])))

    def test_empty_csv(self):
        with self.assertRaises(ValueError):
            parse_csv_text(" ")

    def test_parser_normalizes(self):
        headers, rows = parse_csv_text("Case Ref,Medicine Name,Strength,Date,Source\n DEMO-1 , Amlodipine , 5 mg ,2026-12-20, Home list \n")
        self.assertEqual(headers, ["case_ref", "medicine_name", "strength", "date", "source"])
        self.assertEqual(rows[0]["medicine_name"], "Amlodipine")
        self.assertEqual(rows[0]["case_ref"], "DEMO-1")

    def test_parser_rejects_missing_column(self):
        with self.assertRaises(ValueError):
            parse_csv_text("medicine_name,strength,date,source\nA,5 mg,2026-12-20,Home\n")


    def test_parser_rejects_extra_values_in_a_row(self):
        with self.assertRaisesRegex(ValueError, "more values than the header"):
            parse_csv_text("case_ref,medicine_name,strength,date,source\nD1,Amlodipine,5 mg,1,Home,UNEXPECTED\n")

    def test_parser_rejects_unclosed_quoted_field(self):
        with self.assertRaisesRegex(ValueError, "Could not read the CSV"):
            parse_csv_text('case_ref,medicine_name,strength,date,source\nD1,"Amlodipine,5 mg,1,Home\n')

    def test_parser_keeps_source_line_number_after_blank_line(self):
        _, rows = parse_csv_text(
            "case_ref,medicine_name,strength,date,source\n\nD1,Amlodipine,5 mg,1,Home\n"
        )
        self.assertEqual(rows[0]["_row_number"], 3)

    def test_short_row_is_preserved_for_blank_field_review(self):
        _, rows = parse_csv_text(
            "case_ref,medicine_name,strength,date,source\nD1,Amlodipine,5 mg,1\n"
        )
        self.assertEqual(rows[0]["source"], "")


class ReviewLogicTests(unittest.TestCase):
    def test_blank_fields_flagged(self):
        rows = [{"case_ref": "DEMO-1", "medicine_name": "", "strength": "", "date": "", "source": "Imported"}]
        self.assertEqual({x["type"] for x in build_findings(rows)}, {"missing_medicine_name", "missing_strength", "missing_date"})

    def test_blank_case_reference_is_flagged(self):
        rows = [{"case_ref": "", "medicine_name": "Amlodipine", "strength": "5 mg", "date": "1", "source": "Home"}]
        self.assertTrue(any(x["type"] == "missing_case_reference" for x in build_findings(rows)))

    def test_exact_label_strength_difference_within_case(self):
        rows = [
            {"case_ref": "DEMO-1", "medicine_name": "Amlodipine", "strength": "5 mg", "date": "1", "source": "Home"},
            {"case_ref": "DEMO-1", "medicine_name": "Amlodipine", "strength": "10 mg", "date": "2", "source": "Discharge"},
        ]
        self.assertEqual(sum(x["type"] == "strength_difference" for x in build_findings(rows)), 1)

    def test_same_label_in_different_cases_is_not_compared(self):
        rows = [
            {"case_ref": "DEMO-1", "medicine_name": "Amlodipine", "strength": "5 mg", "date": "1", "source": "Home"},
            {"case_ref": "DEMO-2", "medicine_name": "Amlodipine", "strength": "10 mg", "date": "2", "source": "Discharge"},
        ]
        self.assertFalse(any(x["type"] == "strength_difference" for x in build_findings(rows)))

    def test_label_case_and_spaces_ignored_within_case(self):
        rows = [
            {"case_ref": "DEMO-1", "medicine_name": " Amlodipine ", "strength": "5 mg", "date": "1", "source": "Home"},
            {"case_ref": "demo-1", "medicine_name": "amlodipine", "strength": "10 mg", "date": "2", "source": "Discharge"},
        ]
        self.assertTrue(any(x["type"] == "strength_difference" for x in build_findings(rows)))

    def test_distinct_labels_not_matched(self):
        rows = [
            {"case_ref": "DEMO-1", "medicine_name": "Brand A", "strength": "5 mg", "date": "1", "source": "Home"},
            {"case_ref": "DEMO-1", "medicine_name": "Ingredient A", "strength": "10 mg", "date": "2", "source": "Discharge"},
        ]
        self.assertFalse(any(x["type"] == "strength_difference" for x in build_findings(rows)))

    def test_same_strength_no_difference(self):
        rows = [
            {"case_ref": "DEMO-1", "medicine_name": "Metformin", "strength": "500 mg", "date": "1", "source": "Home"},
            {"case_ref": "DEMO-1", "medicine_name": "Metformin", "strength": "500 mg", "date": "2", "source": "Discharge"},
        ]
        self.assertFalse(any(x["type"] == "strength_difference" for x in build_findings(rows)))

    def test_blank_strength_not_compared(self):
        rows = [
            {"case_ref": "DEMO-1", "medicine_name": "Cetirizine", "strength": "", "date": "1", "source": "Home"},
            {"case_ref": "DEMO-1", "medicine_name": "Cetirizine", "strength": "10 mg", "date": "2", "source": "Discharge"},
        ]
        self.assertFalse(any(x["type"] == "strength_difference" for x in build_findings(rows)))

    def test_summary(self):
        rows = [{"case_ref": "", "medicine_name": "", "strength": "", "date": "", "source": "X"}]
        summary = build_summary(rows, build_findings(rows))
        self.assertEqual(summary["records_reviewed"], 1)
        self.assertEqual(summary["missing_dates"], 1)
        self.assertEqual(summary["missing_case_references"], 1)

    def test_source_context(self):
        rows = [{"case_ref": "DEMO-7", "medicine_name": "", "strength": "", "date": "", "source": "Ward list", "_source_file": "ward.csv", "_row_number": 7}]
        finding = build_findings(rows)[0]
        self.assertEqual(finding["source"], "Ward list")
        self.assertEqual(finding["source_file"], "ward.csv")
        self.assertEqual(finding["row_number"], 7)
        self.assertEqual(finding["case_ref"], "DEMO-7")


    def test_strength_difference_lists_file_and_row_for_every_record(self):
        rows = [
            {"case_ref": "D1", "medicine_name": "Amlodipine", "strength": "5 mg", "date": "1", "source": "Home", "_source_file": "home.csv", "_row_number": 2},
            {"case_ref": "D1", "medicine_name": "Amlodipine", "strength": "10 mg", "date": "2", "source": "Discharge", "_source_file": "discharge.csv", "_row_number": 2},
        ]
        finding = next(item for item in build_findings(rows) if item["type"] == "strength_difference")
        self.assertEqual(
            finding["related_records"],
            [
                {"source_file": "home.csv", "row_number": 2, "source": "Home", "strength": "5 mg"},
                {"source_file": "discharge.csv", "row_number": 2, "source": "Discharge", "strength": "10 mg"},
            ],
        )

    def test_build_findings_does_not_mutate_input_rows(self):
        row = {"case_ref": "D1", "medicine_name": "Amlodipine", "strength": "5 mg", "date": "1", "source": "Home"}
        build_findings([row])
        self.assertNotIn("_row_number", row)


class AuditIntegrityTests(unittest.TestCase):
    def test_valid_audit(self):
        rows = [{"case_ref": "DEMO-1", "medicine_name": "A", "strength": "5 mg", "date": "1", "source": "Home"}]
        self.assertTrue(verify_audit_document(build_audit_document(rows, build_findings(rows))))

    def test_payload_change_fails(self):
        rows = [{"case_ref": "DEMO-1", "medicine_name": "A", "strength": "5 mg", "date": "1", "source": "Home"}]
        doc = build_audit_document(rows, build_findings(rows))
        doc["payload"]["summary"]["records_reviewed"] = 99
        self.assertFalse(verify_audit_document(doc))

    def test_digest_change_fails(self):
        rows = [{"case_ref": "DEMO-1", "medicine_name": "A", "strength": "5 mg", "date": "1", "source": "Home"}]
        doc = build_audit_document(rows, build_findings(rows))
        doc["integrity"]["digest"] = "0" * 64
        self.assertFalse(verify_audit_document(doc))

    def test_wrong_structure_fails(self):
        self.assertFalse(verify_audit_document({"payload": [], "integrity": {}}))

    def test_non_dictionary_fails(self):
        self.assertFalse(verify_audit_document("not an audit"))

    def test_digest_is_valid_hex(self):
        digest = build_audit_document([], [])["integrity"]["digest"]
        self.assertEqual(len(digest), 64)
        int(digest, 16)


if __name__ == "__main__":
    unittest.main()
