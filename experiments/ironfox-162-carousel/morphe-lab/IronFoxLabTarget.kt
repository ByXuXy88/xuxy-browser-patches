package app.template.patches.ironfox.lab

import app.morphe.patcher.patch.ApkFileType
import app.morphe.patcher.patch.AppTarget
import app.morphe.patcher.patch.Compatibility
import app.morphe.patcher.patch.SupportedAbi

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
