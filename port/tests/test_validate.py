import unittest

from shark_port.validate import validate


def _profile(engine: str = "k61258") -> dict:
    base = {
        "schema": 1,
        "generated_by": "shark-port",
        "engine": engine,
        "kernel": "6.12.58-test",
        "boot_sha256": "A" * 64,
        "image_sha256": "B" * 64,
        "profile": {
            "timer_site": 1,
            "timer_low21": 1,
            "copy_low21": 1,
            "selinux_state": 1,
            "panic_on_warn": 1,
            "root_user": 1,
            "init_user_ns": 1,
            "init_ucounts": 1,
            "init_groups": 1,
            "task_cred": 1,
            "cred_uid": 1,
            "k_itimer_it": 1,
        },
        "sites": {
            "timer": {"function": "do_timer_create", "site": 1, "target": 2, "target_name": "x"},
            "copy": {"function": "copy_process", "site": 1, "target": 2, "target_name": "x"},
        },
    }
    if engine == "k61821":
        base["profile"] = {
            "timer_link": 1,
            "rb_alloc_link": 1,
            "selinux_link": 1,
            "user_ns_link": 1,
            "root_user_link": 1,
            "groups_link": 1,
            "ucounts_link": 1,
            "task_link": 1,
            "task_bytes": 5248,
        }
    return base


class ValidateTests(unittest.TestCase):
    def test_accepts_common_profile(self) -> None:
        self.assertEqual(validate(_profile()), [])

    def test_accepts_k61821_profile(self) -> None:
        self.assertEqual(validate(_profile("k61821")), [])

    def test_rejects_missing_field(self) -> None:
        data = _profile()
        del data["profile"]["task_cred"]
        errors = validate(data)
        self.assertTrue(any("task_cred" in error for error in errors))

    def test_rejects_unknown_engine(self) -> None:
        data = _profile()
        data["engine"] = "k99999"
        errors = validate(data)
        self.assertTrue(any("unknown engine" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
