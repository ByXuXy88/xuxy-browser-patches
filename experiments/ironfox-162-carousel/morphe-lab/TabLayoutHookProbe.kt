package app.template.patches.ironfox.lab

import app.morphe.patcher.patch.ApkFileType
import app.morphe.patcher.patch.AppTarget
import app.morphe.patcher.patch.BytecodePatchContext
import app.morphe.patcher.patch.Compatibility
import app.morphe.patcher.patch.PatchException
import app.morphe.patcher.patch.SupportedAbi
import app.morphe.patcher.patch.bytecodePatch
import com.android.tools.smali.dexlib2.AccessFlags
import com.android.tools.smali.dexlib2.Opcode
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction10x
import com.android.tools.smali.dexlib2.iface.instruction.Instruction
import com.android.tools.smali.dexlib2.iface.instruction.ReferenceInstruction
import com.android.tools.smali.dexlib2.iface.reference.MethodReference

private const val TAB_LAYOUT = "Lorg/mozilla/fenix/tabstray/ui/tabpage/TabLayoutKt;"
private const val ENTRY = "TabLayout-WoebZNQ"
private const val GRID = "TabGrid"
private const val LIST = "TabList-JGQXxLc"
private const val MODE = "Lorg/mozilla/fenix/tabstray/redux/state/TabsTrayState\$Mode;"
private const val DRAG_STATE = "Lorg/mozilla/fenix/tabstray/redux/state/TabsTrayState\$DragProcessingState;"
private val callbacks = "Lkotlin/jvm/functions/Function1;".repeat(8)

// Exact parameter strings from classes3.dex in the official 162.0 releases.
internal val entryParameters = "Ljava/util/List;ZZZZI${MODE}ZLme9;Lcrb;ZLjava/lang/Integer;" +
    "$DRAG_STATE${callbacks}Ly77;Ly77;Lyx2;Lgrc;FLy77;Ljava/lang/String;Ly77;Lof3;IIII"
private const val branchParameters = "IIIILyx2;Lof3;Ly77;Ly77;Ly77;Ly77;Lme9;Lcrb;"
private val branchTail = "Ljava/lang/Integer;Ljava/lang/String;Ljava/util/List;" +
    "$callbacks$DRAG_STATE${MODE}ZZZZZ"
private val gridParameters = "${branchParameters}Lgrc;$branchTail"
private val listParameters = "F$branchParameters$branchTail"
internal val ironFoxLabTarget = Compatibility(
    name = "IronFox",
    packageName = "org.ironfoxoss.ironfox",
    apkFileType = ApkFileType.APK,
    targets = listOf(
        AppTarget(
            version = "162.0",
            versionCodes = mapOf(
                SupportedAbi.ARM64_V8A to 2016201458,
                SupportedAbi.X86_64 to 2016201462,
            ),
        ),
    ),
)

@Suppress("unused")
val tabLayoutHookProbe = bytecodePatch(
    name = "IronFox Tab Layout Hook (Lab)",
    description = "Tests the native tab grid hook with two no-op instructions. Does not add the carousel.",
    default = false,
) {
    compatibleWith(ironFoxLabTarget)

    execute {
        val entry = requireStockTabEntry()
        val code = entry.implementation
            ?: throw PatchException("Missing implementation for $TAB_LAYOUT->$ENTRY")

        val gridIndex = code.instructions.requireBranch(GRID, gridParameters)

        // Insert after first so the original invoke index stays valid for the preceding NOP.
        code.addInstruction(gridIndex + 1, BuilderInstruction10x(Opcode.NOP))
        code.addInstruction(gridIndex, BuilderInstruction10x(Opcode.NOP))
    }
}

internal fun BytecodePatchContext.requireStockTabEntry(): app.morphe.patcher.util.proxy.mutableTypes.MutableMethod {
    val tabLayout = mutableClassDefByOrNull(TAB_LAYOUT)
        ?: throw PatchException("Missing $TAB_LAYOUT")
    val entry = tabLayout.methods.singleOrNull { it.name == ENTRY }
        ?.takeIf { AccessFlags.STATIC.isSet(it.accessFlags) && it.hasSignature(entryParameters) }
        ?: throw PatchException("Expected one static $TAB_LAYOUT->$ENTRY with the IronFox 162.0 signature")
    val code = entry.implementation
        ?: throw PatchException("Missing implementation for $TAB_LAYOUT->$ENTRY")
    code.instructions.requireBranch(GRID, gridParameters)
    code.instructions.requireBranch(LIST, listParameters)
    return entry
}

private fun MethodReference.hasSignature(parameters: String) =
    returnType == "V" && parameterTypes.joinToString("") == parameters

private fun List<Instruction>.requireBranch(name: String, parameters: String): Int {
    val call = withIndex().singleOrNull { (_, instruction) ->
        val ref = (instruction as? ReferenceInstruction)?.reference as? MethodReference
        ref?.definingClass == TAB_LAYOUT && ref.name == name
    } ?: throw PatchException("Expected one reference to $TAB_LAYOUT->$name in $ENTRY")
    val ref = (call.value as ReferenceInstruction).reference as MethodReference
    if (call.value.opcode != Opcode.INVOKE_STATIC_RANGE || !ref.hasSignature(parameters)) {
        throw PatchException("Expected invoke-static/range with the IronFox 162.0 signature for $TAB_LAYOUT->$name")
    }
    return call.index
}
