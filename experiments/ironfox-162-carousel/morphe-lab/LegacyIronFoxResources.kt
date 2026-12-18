package app.template.patches.ironfox.lab

import app.morphe.patcher.patch.PatchException
import app.morphe.patcher.patch.resourcePatch

private const val ANDROID_NS = "http://schemas.android.com/apk/res/android"
private const val WINDSCRIBE = "com.windscribe.vpn"
private const val WINDSCRIBE_PERMISSION = "app.xuxy.lab.windscribe.permission.CONTROL"
private const val WINDSCRIBE_CLIENT = "app.xuxy.lab.windscribe.CLIENT"

private object LegacyResourceAnchor

private val legacyIconNames = listOf(
    "abla", "adguard", "gmail", "hm", "iptvextreme", "peerflix",
    "proton", "quiron", "solred", "spliiit", "toyota", "windscribe",
).map { "morphe_private_shortcut_$it" } + "xuxy_windscribe_toolbar_logo"

private val oledColors = mapOf(
    "surface" to "#000000",
    "surface_container_low" to "#171519",
    "surface_container_highest" to "#252428",
    "surface_container_selected" to "#3E2976",
    "on_surface" to "#D6D5DA",
    "on_surface_variant" to "#A6A4A9",
    "outline_variant" to "#312F33",
)

internal val legacyIronFoxResources = resourcePatch {
    compatibleWith(ironFoxLabTarget)
    execute {
        for (name in legacyIconNames) {
            val resource = "res/drawable-nodpi/$name.png"
            val target = get(resource, false)
            if (target.exists()) throw PatchException("Drawable already exists: $resource")
            target.parentFile.mkdirs()
            val stream = LegacyResourceAnchor::class.java.getResourceAsStream("/legacy-ironfox/$resource")
                ?: throw PatchException("Missing local IronFox art: $resource")
            stream.use { input -> target.outputStream().use { output -> input.copyTo(output) } }
        }
        val quit = get("res/drawable/morphe_ironfox_quit_power.xml", false)
        if (quit.exists()) throw PatchException("Quit drawable already exists")
        quit.parentFile.mkdirs()
        quit.writeText(
            """<vector xmlns:android="$ANDROID_NS"
                android:width="24dp" android:height="24dp"
                android:viewportWidth="24" android:viewportHeight="24">
                <path android:pathData="M12,3 L12,11 M7.05,6.6 A8,8 0,1 0,16.95 6.6"
                    android:strokeColor="#FF000000" android:strokeWidth="2"
                    android:strokeLineCap="round" />
            </vector>""".trimIndent(),
        )
        document("res/values/colors.xml").use { colors ->
            val root = colors.documentElement
            for ((role, value) in oledColors) {
                val name = "morphe_firefox_oled_$role"
                val existing = root.getElementsByTagName("color")
                if ((0 until existing.length).any {
                    (existing.item(it) as org.w3c.dom.Element).getAttribute("name") == name
                }) throw PatchException("OLED color already exists: $name")
                val color = colors.createElement("color")
                color.setAttribute("name", name)
                color.textContent = value
                root.appendChild(color)
            }
        }
        document("AndroidManifest.xml").use { manifest ->
            val root = manifest.documentElement
            fun add(parent: org.w3c.dom.Element, tag: String, name: String, value: String? = null) {
                val children = parent.getElementsByTagName(tag)
                if ((0 until children.length).any {
                    (children.item(it) as org.w3c.dom.Element).getAttributeNS(ANDROID_NS, "name") == name
                }) throw PatchException("IronFox manifest entry already exists: $name")
                val child = manifest.createElement(tag)
                child.setAttributeNS(ANDROID_NS, "android:name", name)
                if (value != null) child.setAttributeNS(ANDROID_NS, "android:value", value)
                parent.appendChild(child)
            }
            val queries = root.getElementsByTagName("queries").item(0) as? org.w3c.dom.Element
                ?: throw PatchException("Stock IronFox queries element missing")
            val application = root.getElementsByTagName("application").item(0) as? org.w3c.dom.Element
                ?: throw PatchException("Stock IronFox application element missing")
            add(queries, "package", WINDSCRIBE)
            add(root, "uses-permission", WINDSCRIBE_PERMISSION)
            add(application, "meta-data", WINDSCRIBE_CLIENT, "true")
        }
    }
}
