import unittest

from scripts.citation_evidence_redaction import citation_evidence_redaction_violations


class CitationEvidenceRedactionTests(unittest.TestCase):
    def test_metadata_only_citation_passes(self):
        record = {'citation_id': 'cite-1', 'source_id': 'handbook/api', 'page': 4}
        self.assertEqual((), citation_evidence_redaction_violations([record]))

    def test_duplicate_missing_and_content_bearing_records_fail(self):
        record = {'citation_id': 'cite-1', 'source_id': '', 'snippet': 'secret'}
        violations = citation_evidence_redaction_violations([record, record])
        self.assertIn('record_0:source_id_is_required', violations)
        self.assertIn('record_0:evidence_contains_forbidden_content_fields', violations)
        self.assertIn('record_1:citation_id_must_be_unique', violations)
