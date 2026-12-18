package app.template.patches.ironfox.lab

import app.morphe.patcher.patch.PatchException
import app.morphe.patcher.patch.bytecodePatch
import com.android.tools.smali.dexlib2.Opcode
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction10x
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction11x
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction21t
import com.android.tools.smali.dexlib2.builder.instruction.BuilderInstruction3rc
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableMethodReference

@Suppress("unused")
val carouselRenderPilot = bytecodePatch(
    name = "IronFox Tab Carousel (Emulator Lab)",
    description = "Experimental renderer for isolated tests of IronFox 162.0.",
    default = false,
) {
    compatibleWith(ironFoxLabTarget)
    extendWith("extensions/ironfox-carousel.mpe")

    execute {
        val entry = requireStockTabEntry()
        val code = entry.implementation
            ?: throw PatchException("Missing tab layout implementation")
        val parameters = entry.parameterTypes.map(CharSequence::toString)
        val firstParameter = code.registerCount - parameters.size
        if (parameters.any { it == "J" || it == "D" } || firstParameter < 1) {
            throw PatchException("Unexpected register layout for the IronFox renderer hook")
        }
        val bridge = ImmutableMethodReference(
            "Lapp/template/extension/ironfoxlab/TabLayoutBridge;",
            "tryRender",
            parameters,
            "Z",
        )
        val fallback = code.newLabelForIndex(0)
        code.addInstruction(0, BuilderInstruction3rc(
            Opcode.INVOKE_STATIC_RANGE, firstParameter, parameters.size, bridge,
        ))
        code.addInstruction(1, BuilderInstruction11x(Opcode.MOVE_RESULT, 0))
        code.addInstruction(2, BuilderInstruction21t(Opcode.IF_EQZ, 0, fallback))
        code.addInstruction(3, BuilderInstruction10x(Opcode.RETURN_VOID))
    }
}
