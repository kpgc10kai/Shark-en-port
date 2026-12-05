package com.shark.kty.port

import org.json.JSONObject

class PortProfileException(message: String) : Exception(message)

/**
 * Parsed form of the `shark-port --wire` profile JSON.
 *
 * Addresses are kept as hex strings so values above 2^63 never pass through a
 * lossy Long/Double conversion. The native runner converts them when needed.
 */
data class PortProfile(
    val engine: String,
    val kernel: String,
    val device: String?,
    val bootSha256: String,
    val imageSha256: String,
    val values: Map<String, String>,
    val sites: Map<String, Map<String, String>>,
) {
    companion object {
        private val ENGINES = setOf("k61157", "k61258", "k61269", "k66118", "k61821")
        private val COMMON = setOf(
            "timer_site", "timer_low21", "copy_low21",
            "selinux_state", "panic_on_warn", "root_user",
            "init_user_ns", "init_ucounts", "init_groups",
            "task_cred", "cred_uid", "k_itimer_it",
        )
        private val K61821 = setOf(
            "timer_link", "rb_alloc_link", "selinux_link", "user_ns_link",
            "root_user_link", "groups_link", "ucounts_link", "task_link",
            "task_bytes",
        )
        private val HASH = Regex("^[0-9A-Fa-f]{64}$")
        private val HEX = Regex("^0x[0-9a-fA-F]+$")

        fun parse(text: String): PortProfile {
            val root = try {
                JSONObject(text)
            } catch (e: Exception) {
                throw PortProfileException("invalid JSON: ${e.message}")
            }

            if (root.opt("schema") != 1) {
                throw PortProfileException("schema must be 1")
            }
            val engine = root.optString("engine", "")
            if (engine !in ENGINES) {
                throw PortProfileException("unknown engine: $engine")
            }
            val kernel = root.optString("kernel", "")
            if (kernel.isBlank()) {
                throw PortProfileException("missing kernel")
            }
            val boot = root.optString("boot_sha256", "")
            val image = root.optString("image_sha256", "")
            if (!HASH.matches(boot)) {
                throw PortProfileException("boot_sha256 must be 64 hex characters")
            }
            if (!HASH.matches(image)) {
                throw PortProfileException("image_sha256 must be 64 hex characters")
            }

            val profile = root.optJSONObject("profile")
                ?: throw PortProfileException("missing profile object")
            val required = if (engine == "k61821") K61821 else COMMON
            val values = LinkedHashMap<String, String>()
            for (key in required) {
                if (!profile.has(key)) {
                    throw PortProfileException("missing profile field: $key")
                }
                val value = profile.opt(key)?.toString()
                    ?: throw PortProfileException("null profile field: $key")
                if (!HEX.matches(value) && value.toLongOrNull() == null) {
                    throw PortProfileException("profile field $key is not a number: $value")
                }
                values[key] = value
            }

            val sitesJson = root.optJSONObject("sites")
                ?: throw PortProfileException("missing sites object")
            val sites = LinkedHashMap<String, Map<String, String>>()
            for (name in listOf("timer", "copy")) {
                val site = sitesJson.optJSONObject(name)
                    ?: throw PortProfileException("missing site: $name")
                val siteValues = LinkedHashMap<String, String>()
                for (key in listOf("function", "site", "target", "target_name")) {
                    val value = site.opt(key)?.toString()
                        ?: throw PortProfileException("missing site field: $name.$key")
                    siteValues[key] = value
                }
                sites[name] = siteValues
            }

            return PortProfile(
                engine = engine,
                kernel = kernel,
                device = root.optString("device", "").ifBlank { null },
                bootSha256 = boot,
                imageSha256 = image,
                values = values,
                sites = sites,
            )
        }
    }
}
