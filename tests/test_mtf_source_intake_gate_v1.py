import tempfile
import unittest
import zipfile
from pathlib import Path

from mtf_source_intake_gate_v1 import audit_archive, IntakeError


class SourceIntakeGateTests(unittest.TestCase):
    def make_zip(self, root, name, member, rows):
        path = Path(root) / name
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr(member, rows)
            zf.writestr("metadata.txt", "HistData.com archive label")
        return path

    def test_valid_annual_archive_is_structural_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_zip(
                tmp, "HISTDATA_COM_MT_GBPUSD_M12020.zip",
                "DAT_MT_GBPUSD_M1_2020.csv",
                "20200102,000000,1.1,1.2,1.0,1.15,12\n"
                "20200102,000100,1.15,1.21,1.1,1.2,15\n",
            )
            result = audit_archive(path)
            self.assertEqual(result["structural_status"], "STRUCTURAL_PASS")
            self.assertEqual(result["rows"], 2)
            self.assertEqual(result["clock_status"], "UNVERIFIED_NO_UTC_CONVERSION")
            self.assertEqual(result["production_pivot_eligibility"], "BLOCKED")

    def test_accepts_single_conventional_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_zip(
                tmp, "HISTDATA_COM_MT_GBPUSD_M12020.zip",
                "DAT_MT_GBPUSD_M1_2020.csv",
                "date,time,open,high,low,close,volume\\n"
                "20200102,000000,1.1,1.2,1.0,1.15,12\\n",
            )
            result = audit_archive(path)
            self.assertEqual(result["rows"], 1)
            self.assertEqual(result["structural_status"], "STRUCTURAL_PASS")

    def test_rejects_mixed_year_archive_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "GBPUSD_M1_MASTER_2016_2026_V1.zip"
            path.write_bytes(b"not opened")
            with self.assertRaises(IntakeError):
                audit_archive(path)

    def test_rejects_wrong_year_inside_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_zip(
                tmp, "HISTDATA_COM_MT_GBPUSD_M12020.zip",
                "DAT_MT_GBPUSD_M1_2020.csv",
                "20210102,000000,1.1,1.2,1.0,1.15,12\n",
            )
            with self.assertRaises(IntakeError):
                audit_archive(path)

    def test_flags_duplicate_timestamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            row = "20200102,000000,1.1,1.2,1.0,1.15,12\n"
            path = self.make_zip(tmp, "HISTDATA_COM_MT_GBPUSD_M12020.zip",
                                 "DAT_MT_GBPUSD_M1_2020.csv", row + row)
            result = audit_archive(path)
            self.assertEqual(result["duplicate_timestamps"], 1)
            self.assertEqual(result["structural_status"], "STRUCTURAL_FAIL")

    def test_rejects_2025_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "HISTDATA_COM_MT_GBPUSD_M12025.zip"
            path.write_bytes(b"not opened")
            with self.assertRaises(IntakeError):
                audit_archive(path)


if __name__ == "__main__":
    unittest.main()
