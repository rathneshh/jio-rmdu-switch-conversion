#!/usr/bin/env python3
"""Unit tests for firmware detection and pipeline selection in provision_new_rmdu.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import provision_new_rmdu as prov


class TestFirmwareBranching(unittest.TestCase):
    def test_classify_r1033(self):
        profile, ver = prov.classify_firmware_probe(
            "cat /etc/version 2>/dev/null || true\nJRDU4301_R1.0.33\n",
            "flash get SSH_ENABLE\nSSH_ENABLE=0\n",
            "flash get PORT_VLAN_TRUNK\nUsage: flash cmd\n",
        )
        self.assertEqual(profile, "r1033")
        self.assertEqual(ver, "JRDU4301_R1.0.33")

    def test_classify_r108_by_trunk_and_version(self):
        profile, ver = prov.classify_firmware_probe(
            "cat /etc/version 2>/dev/null || true\nJRDU4301_R1.0.8\n",
            "flash get SSH_ENABLE\nUsage: flash cmd\n",
            "flash get PORT_VLAN_TRUNK\nPORT_VLAN_TRUNK=0101010101010101\n",
        )
        self.assertEqual(profile, "r108")
        self.assertEqual(ver, "JRDU4301_R1.0.8")

    def test_classify_unknown_raises(self):
        with self.assertRaises(RuntimeError):
            prov.classify_firmware_probe("UNKNOWN_FW\n", "Usage:\n", "Usage:\n")

    def test_r108_pipeline_commands(self):
        cmds = dict(prov.build_conversion_pipeline("r108"))
        self.assertIn("Unblocking Untagged Frames on All 8 Ports", cmds)
        self.assertIn("PORT_VLAN_TRUNK 0000000000000000", cmds["Unblocking Untagged Frames on All 8 Ports"])
        self.assertIn("vlan -a -i 10 -p 0 -m 0x1ff -t 0x100", cmds["Replacing Carrier VLANs with Flat Untagged VLAN 10"])
        all_cmd_text = "\n".join(cmds.values())
        self.assertNotIn("SSH_ENABLE", all_cmd_text)
        self.assertNotIn("TELNET_ENABLE", all_cmd_text)
        self.assertNotIn("vlan -e 0", all_cmd_text)

    def test_r1033_pipeline_commands(self):
        cmds = dict(prov.build_conversion_pipeline("r1033"))
        self.assertIn("Disabling Carrier VLANs in Flash MIB", cmds)
        self.assertIn("vlan -e 0", cmds["Disabling Carrier VLANs in Flash MIB"])
        self.assertIn("Committing Permanent SSH/Telnet Network Access", cmds)


if __name__ == "__main__":
    unittest.main()
