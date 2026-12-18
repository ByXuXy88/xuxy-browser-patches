package app.template.patches.ironfox.lab

import app.morphe.patcher.patch.PatchException
import app.morphe.patcher.patch.bytecodePatch
import app.morphe.patcher.util.proxy.mutableTypes.MutableAnnotation
import app.morphe.patcher.util.proxy.mutableTypes.MutableField
import app.morphe.patcher.util.proxy.mutableTypes.MutableMethod
import com.android.tools.smali.dexlib2.Opcodes
import com.android.tools.smali.dexlib2.dexbacked.DexBackedDexFile
import com.android.tools.smali.dexlib2.iface.ClassDef
import com.android.tools.smali.dexlib2.writer.io.MemoryDataStore
import com.android.tools.smali.dexlib2.writer.pool.DexPool
import java.io.File
import java.io.InputStream
import java.security.MessageDigest
import java.util.zip.ZipFile

private val originalClasses = (
    listOf(
        "HomeActivity",
        "components/menu/MenuItemsRegistry",
        "components/toolbar/BrowserToolbarMiddleware",
        "home/HomeFragment",
        "home/toolbar/BrowserToolbarMiddleware",
        "home/topsites/TopSitesKt",
        "home/topsites/controller/DefaultTopSiteController",
        "settings/CustomizationFragment",
        "settings/SettingsMenuItemProvider",
        "settings/deletebrowsingdata/DefaultDeleteBrowsingDataController",
        "settings/deletebrowsingdata/QuitMenuItemProvider\$onEvent\$1",
        "settings/deletebrowsingdata/QuitMenuItemProvider",
        "tabstray/ui/tabpage/TabLayoutKt",
        "utils/Settings",
    ).map { "Lorg/mozilla/fenix/$it;" } + "Lw75;"
).toSet()

private val extensionPrefixes = listOf("firefoxdials", "firefoxtoolbar", "firefoxquit", "ironfoxlab")
    .map { "Lapp/template/extension/$it/" }
// Standalone extension DEX files use the non-container DEX format.
private val opcodes = Opcodes.forApi(30)
private val dexName = Regex("""classes(?:[2-9]|[1-9][0-9]+)?\.dex""")

private fun readDex(input: InputStream) = input.buffered().use {
    DexBackedDexFile.fromInputStream(null, it).classes
}

private fun writeDex(classes: Iterable<ClassDef>): ByteArray {
    val pool = DexPool(opcodes)
    classes.sortedBy { it.type }.forEach(pool::internClass)
    val output = MemoryDataStore()
    pool.writeTo(output)
    return output.data
}

private fun fingerprint(type: ClassDef): String =
    MessageDigest.getInstance("SHA-256").digest(writeDex(listOf(type))).joinToString("") {
        "%02x".format(it)
    }

private fun collect(apk: File, entryAllowed: (String) -> Boolean): Map<String, ClassDef> {
    val classes = linkedMapOf<String, ClassDef>()
    ZipFile(apk).use { zip ->
        for (entry in zip.entries()) {
            if (!dexName.matches(entry.name) || !entryAllowed(entry.name)) continue
            for (type in readDex(zip.getInputStream(entry))) {
                check(classes.put(type.type, type) == null) { "Duplicate class ${type.type} in ${apk.name}" }
            }
        }
    }
    return classes
}

/** Build-time tool. The Python entry point pins the two source APKs before invoking this. */
object PrepareRecoveredIronFoxPack {
    @JvmStatic
    fun main(args: Array<String>) {
        require(args.size == 3) { "Usage: ORIGINAL.apk TESTED_COMBINED.apk OUTPUT_DIR" }
        val stock = collect(File(args[0])) { true }
        val subset = collect(File(args[1])) { it in (4..9).map { index -> "classes$index.dex" } }
        check(subset.keys.intersect(stock.keys) == originalClasses) { "Unexpected modified class set" }
        val replacement = originalClasses.sorted().map(subset::getValue)
        val extension = subset.filterKeys { it !in originalClasses }
        check(extension.keys.all { type ->
            extensionPrefixes.any(type::startsWith) || type == "Lcom/android/tools/r8/annotations/LambdaMethod;"
        }) { "Unexpected extension class namespace" }
        val output = File(args[2])
        output.resolve("stock-fingerprints.txt").writeText(originalClasses.sorted().joinToString("\n") {
            "$it ${fingerprint(stock.getValue(it))}"
        } + "\n")
        output.resolve("replacements.dex").writeBytes(writeDex(replacement))
        output.resolve("extensions.mpe").writeBytes(writeDex(extension.values))
        println("Prepared ${replacement.size} pinned stock classes and ${extension.size} local extension classes")
    }
}

object VerifyRecoveredIronFoxPack {
    @JvmStatic
    fun main(args: Array<String>) {
        require(args.size == 2) { "Usage: RECOVERED.mpp PATCHED.apk" }
        val expected = ZipFile(args[0]).use { bundle ->
            listOf("replacements.dex", "extensions.mpe").flatMap { name ->
                val entry = bundle.getEntry("legacy-ironfox/$name")
                    ?: error("Missing recovered payload $name")
                readDex(bundle.getInputStream(entry))
            }
        }
        val output = collect(File(args[1])) { true }
        val changed = expected.filter { expectedClass ->
            val actual = output[expectedClass.type]
            actual == null || fingerprint(actual) != fingerprint(expectedClass)
        }
        check(changed.isEmpty()) { "Recovered class verification failed: ${changed.map { it.type }}" }
        println("Verified ${expected.size} recovered classes in the patched APK")
    }
}

private fun bundleResource(name: String): InputStream =
    PrepareRecoveredIronFoxPack::class.java.getResourceAsStream("/legacy-ironfox/$name")
        ?: throw PatchException("Missing local IronFox payload: $name")

@Suppress("unused")
val recoveredIronFoxPack = bytecodePatch(
    name = "IronFox 162 Recovered Pack (Lab)",
    description = "Applies the pinned carousel, toolbar, Quit, OLED and shortcuts from the local QA pack.",
    default = false,
) {
    compatibleWith(ironFoxLabTarget)
    dependsOn(legacyIronFoxResources)
    extendWith("legacy-ironfox/extensions.mpe")
    execute {
        val pins = bundleResource("stock-fingerprints.txt").bufferedReader().useLines { lines ->
            lines.associate {
                val parts = it.split(' ', limit = 2)
                parts[0] to parts[1]
            }
        }
        val replacement = readDex(bundleResource("replacements.dex")).associateBy { it.type }
        if (pins.keys != originalClasses || replacement.keys != originalClasses) {
            throw PatchException("Unexpected set of IronFox classes")
        }
        // Check the whole original scope before applying any replacement. Do not mix this
        // recovered snapshot with a second patch targeting these release-specific classes.
        val targets = pins.mapValues { (type, expected) ->
            val original = classDefByOrNull(type) ?: throw PatchException("Missing IronFox class $type")
            if (fingerprint(original) != expected) throw PatchException("IronFox class changed: $type")
            mutableClassDefBy(original)
        }
        for ((type, target) in targets) {
            val updated = replacement.getValue(type)
            target.setAccessFlags(updated.accessFlags)
            target.setSuperClass(updated.superclass)
            target.setSourceFile(updated.sourceFile)
            target.interfaces.apply { clear(); addAll(updated.interfaces) }
            target.annotations.apply { clear(); addAll(updated.annotations.map(::MutableAnnotation)) }
            target.fields.apply { clear(); addAll(updated.fields.map(::MutableField)) }
            target.methods.apply { clear(); addAll(updated.methods.map(::MutableMethod)) }
        }
    }
}
