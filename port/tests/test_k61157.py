import unittest

from shark_port.k61157 import K61157Error, make_block


def _profile():
    return {
        "engine": "k61157",
        "kernel": "6.1.157-test",
        "boot_sha256": "ABCDEF123456" + "0" * 52,
        "profile": {
            "timer_site": 0xFFFFFFC00844BCAC,
            "timer_low21": 0x4BCAC,
            "copy_low21": 0x1EC6B4,
            "selinux_state": 0xFFFFFFC00A29BDA0,
            "panic_on_warn": 0xFFFFFFC00A04B2C8,
            "root_user": 0xFFFFFFC00A070D40,
            "init_user_ns": 0xFFFFFFC00A070AB0,
            "init_ucounts": 0xFFFFFFC00A0725C8,
            "init_groups": 0xFFFFFFC00A072060,
            "task_cred": 0x838,
            "cred_uid": 0x4,
        },
    }


class K61157Tests(unittest.TestCase):
    def test_block_uses_derived_values(self):
        block = make_block(_profile())
        self.assertIn("#elif defined(IC_PROFILE_PORT_ABCDEF12_61157)", block)
        self.assertIn("0xffffffc00844bcacULL", block)
        self.assertIn("0x1ec6b4ULL", block)
        self.assertIn("TODO", block)

    def test_rejects_other_engine(self):
        profile = _profile()
        profile["engine"] = "k61269"
        with self.assertRaises(K61157Error):
            make_block(profile)


if __name__ == "__main__":
    unittest.main()
