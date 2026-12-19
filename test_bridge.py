import unittest
from bridge import frame, parse, ACTIONS


class Protocol(unittest.TestCase):
    def test_actions(self):
        for cmd in ACTIONS:
            self.assertEqual(parse(frame(f"CMD,42,{cmd}")), (42, cmd))

    def test_corrupt(self):
        packet = frame("CMD,2,LEFT")
        for bad in (packet[:-1], packet.replace(b"LEFT", b"RIGHT"), b"boot\n", b""):
            with self.assertRaises(ValueError):
                parse(bad)

    def test_fields(self):
        for body in ("SIM,2,LEFT", "CMD,-1,HOVER", "CMD,65536,HOVER", "CMD,2,JUMP"):
            with self.assertRaises(ValueError):
                parse(frame(body))

    def test_duplicate_and_late(self):
        for seq in (8, 9):
            with self.assertRaises(ValueError):
                parse(frame(f"CMD,{seq},RIGHT"), 9)

    def test_wrap(self):
        self.assertEqual(parse(frame("CMD,0,HOVER"), 65535), (0, "HOVER"))
