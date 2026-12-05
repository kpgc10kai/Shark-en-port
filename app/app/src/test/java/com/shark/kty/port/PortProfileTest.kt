package com.shark.kty.port

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class PortProfileTest {
    private fun profileJson(
        engine: String = "k61258",
        kernel: String = "6.12.58-test",
        omit: String? = null,
    ): String {
        val fields = listOf(
            "timer_site", "timer_low21", "copy_low21",
            "selinux_state", "panic_on_warn", "root_user",
            "init_user_ns", "init_ucounts", "init_groups",
            "task_cred", "cred_uid", "k_itimer_it",
        ).filter { it != omit }.joinToString(",") { "\"$it\":\"0x1\"" }
        return """
        {
          "schema": 1,
          "engine": "$engine",
          "kernel": "$kernel",
          "boot_sha256": "${"A".repeat(64)}",
          "image_sha256": "${"B".repeat(64)}",
          "profile": { $fields },
          "sites": {
            "timer": {"function":"do_timer_create","site":"0x2","target":"0x3","target_name":"x"},
            "copy": {"function":"copy_process","site":"0x4","target":"0x5","target_name":"y"}
          }
        }
        """.trimIndent()
    }

    @Test
    fun parsesWireProfile() {
        val profile = PortProfile.parse(profileJson())
        assertEquals("k61258", profile.engine)
        assertEquals("6.12.58-test", profile.kernel)
        assertEquals("0x1", profile.values["timer_site"])
        assertEquals("0x2", profile.sites["timer"]?.get("site"))
    }

    @Test
    fun rejectsUnknownEngine() {
        assertThrows(PortProfileException::class.java) {
            PortProfile.parse(profileJson(engine = "k99999"))
        }
    }

    @Test
    fun rejectsMissingField() {
        assertThrows(PortProfileException::class.java) {
            PortProfile.parse(profileJson(omit = "task_cred"))
        }
    }

    @Test
    fun rejectsBadHash() {
        val json = profileJson().replace("A".repeat(64), "not-a-hash")
        assertThrows(PortProfileException::class.java) {
            PortProfile.parse(json)
        }
    }
}
