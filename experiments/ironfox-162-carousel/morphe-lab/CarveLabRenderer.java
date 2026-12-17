import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.dexbacked.DexBackedDexFile;
import com.android.tools.smali.dexlib2.iface.ClassDef;
import com.android.tools.smali.dexlib2.iface.Method;
import com.android.tools.smali.dexlib2.iface.reference.FieldReference;
import com.android.tools.smali.dexlib2.iface.reference.MethodReference;
import com.android.tools.smali.dexlib2.immutable.ImmutableClassDef;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableFieldReference;
import com.android.tools.smali.dexlib2.immutable.reference.ImmutableMethodReference;
import com.android.tools.smali.dexlib2.rewriter.DexRewriter;
import com.android.tools.smali.dexlib2.rewriter.FieldReferenceRewriter;
import com.android.tools.smali.dexlib2.rewriter.MethodReferenceRewriter;
import com.android.tools.smali.dexlib2.rewriter.Rewriter;
import com.android.tools.smali.dexlib2.rewriter.RewriterModule;
import com.android.tools.smali.dexlib2.rewriter.Rewriters;
import com.android.tools.smali.dexlib2.rewriter.TypeRewriter;
import com.android.tools.smali.dexlib2.writer.io.FileDataStore;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import com.android.tools.smali.smali.Smali;
import com.android.tools.smali.smali.SmaliOptions;
import java.io.BufferedInputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.regex.Pattern;
import java.util.zip.ZipFile;

/** Stages only renderer-owned classes. The output DEX is not a release extension. */
class CarveLabRenderer {
    private static final String LAB_SHA =
        "13657ce9251fb20d3c37982de21fb36072189e6d6c6804c20eb00fcf88c2cf42";
    private static final String PAGE = "org.mozilla.fenix.tabstray.ui.tabpage.";
    private static final String NAMESPACE = "Lapp/template/extension/ironfoxlab/";
    private static final Pattern DEX_NAME = Pattern.compile("classes\\d*\\.dex");
    private static final Pattern METHOD = Pattern.compile("(L[^;]+;)->([^()]+)\\(([^)]*)\\)(.+)");
    private static final Pattern FIELD = Pattern.compile("(L[^;]+;)->([^:]+):(.+)");
    private static final Pattern PARAMETER = Pattern.compile("\\[*(?:[ZBCSIFJD]|L[^;]+;)");
    private static final Pattern CLASS_MAP = Pattern.compile(
        "^" + Pattern.quote(PAGE) + "((?:ComposableSingletons\\$)?TabCarouselKt[^ ]*) -> ([^ ]+):$"
    );
    private static final Pattern DRAG_MAP = Pattern.compile(
        "^androidx\\.compose\\.foundation\\.gestures\\."
            + "(DragGestureDetectorKt(?:\\$detectVerticalDragGestures\\$5(?:\\$\\$ExternalSyntheticLambda[01])?"
            + "|\\$awaitVerticalPointerSlopOrCancellation\\$1|\\$verticalDrag\\$1)?)"
            + " -> (hl5|fl5|gl5|al5|kl5|el5):$"
    );

    public static void main(String[] args) throws Exception {
        if (args.length != 5 || !args[4].endsWith(".dex")) {
            throw new IllegalArgumentException(
                "Expected lab APK, R8 class map, audited type aliases, method aliases, and staging .dex output"
            );
        }
        Path lab = Path.of(args[0]);
        Path output = Path.of(args[4]);
        MessageDigest checksum = MessageDigest.getInstance("SHA-256");
        try (var input = new DigestInputStream(Files.newInputStream(lab), checksum)) {
            input.transferTo(java.io.OutputStream.nullOutputStream());
        }
        if (!LAB_SHA.equals(HexFormat.of().formatHex(checksum.digest()))) {
            throw new IllegalArgumentException("Input does not match the pinned Nightly QA APK");
        }

        Map<String, String> renamed = new TreeMap<>();
        String mapId = null;
        try (var source = Files.newBufferedReader(Path.of(args[1]))) {
            String line;
            while ((line = source.readLine()) != null) {
                if (line.startsWith("# pg_map_id: ")) {
                    if (mapId != null) throw new IllegalArgumentException("Duplicate R8 map ID");
                    mapId = line.substring(13).strip();
                }
                var match = CLASS_MAP.matcher(line);
                if (!match.matches()) {
                    match = DRAG_MAP.matcher(line);
                    if (!match.matches()) continue;
                }
                String original = "L" + match.group(2).replace('.', '/') + ";";
                String staged = NAMESPACE + match.group(1).replace('.', '/') + ";";
                if (renamed.containsValue(staged) || renamed.putIfAbsent(original, staged) != null) {
                    throw new IllegalArgumentException("Ambiguous renderer class: " + original);
                }
            }
        }
        if (mapId == null || !mapId.matches("[0-9a-f]{64}") || renamed.size() != 15) {
            throw new IllegalArgumentException("Expected the pinned carousel and gesture declarations");
        }

        Map<String, ClassDef> renderer = new TreeMap<>();
        boolean foundMap = false;
        try (var apk = new ZipFile(lab.toFile())) {
            for (var entry : apk.stream().filter(it -> DEX_NAME.matcher(it.getName()).matches()).toList()) {
                try (var input = new BufferedInputStream(apk.getInputStream(entry))) {
                    var dex = DexBackedDexFile.fromInputStream(null, input);
                    String marker = "\"pg-map-id\":\"" + mapId + "\"";
                    foundMap |= dex.getStringReferences().stream().anyMatch(
                        ref -> ref.getString().startsWith("~~R8{") && ref.getString().contains(marker)
                    );
                    for (var cls : dex.getClasses()) {
                        if (renamed.containsKey(cls.getType()) && renderer.putIfAbsent(cls.getType(), cls) != null) {
                            throw new IllegalArgumentException("Duplicate DEX definition: " + cls.getType());
                        }
                    }
                }
            }
        }
        if (!foundMap || !renderer.keySet().equals(renamed.keySet())) {
            throw new IllegalArgumentException("R8 map or renderer classes do not match the APK");
        }

        Map<String, String> stagedTypes = new TreeMap<>(renamed);
        stagedTypes.put("Loq9;", NAMESPACE + "PagerPageCount;");
        stagedTypes.put("Ldo8;", NAMESPACE + "PagerTabKey;");
        stagedTypes.put("Lvn;", NAMESPACE + "DragStart;");
        stagedTypes.put("Lna5;", NAMESPACE + "DragCancel;");
        stagedTypes.put("Llb4;", NAMESPACE + "DragDelta;");
        var shortType = Pattern.compile("L[a-z][a-z0-9]{1,5}(?:\\$[A-Za-z0-9]+)*;");
        for (String line : Files.readAllLines(Path.of(args[2]))) {
            if (line.isBlank() || line.startsWith("#")) continue;
            String[] pair = line.split("\\s+", -1);
            if (pair.length != 2 || !shortType.matcher(pair[0]).matches()
                    || !shortType.matcher(pair[1]).matches()) {
                throw new IllegalArgumentException("Invalid stock DEX type alias: " + line);
            }
            if (stagedTypes.putIfAbsent(pair[0], pair[1]) != null) {
                throw new IllegalArgumentException("Duplicate alias or renderer-owned class: " + pair[0]);
            }
        }
        Map<String, MethodReference> stagedMethods = new TreeMap<>();
        for (String line : Files.readAllLines(Path.of(args[3]))) {
            if (line.isBlank() || line.startsWith("#")) continue;
            String[] pair = line.split("\\s+", -1);
            if (pair.length != 2 || !METHOD.matcher(pair[0]).matches()
                    || stagedMethods.putIfAbsent(pair[0], parseMethod(pair[1])) != null) {
                throw new IllegalArgumentException("Invalid or duplicate method alias: " + line);
            }
        }
        Path companionFiles = Path.of(args[3]).toAbsolutePath().getParent();
        Map<String, FieldReference> stagedFields = new TreeMap<>();
        for (String line : Files.readAllLines(companionFiles.resolve("renderer-fields.tsv"))) {
            if (line.isBlank() || line.startsWith("#")) continue;
            String[] pair = line.split("\\s+", -1);
            if (pair.length != 2 || !FIELD.matcher(pair[0]).matches()) {
                throw new IllegalArgumentException("Invalid field alias: " + line);
            }
            var field = FIELD.matcher(pair[1]);
            if (!field.matches() || !PARAMETER.matcher(field.group(3)).matches()
                    || stagedFields.putIfAbsent(pair[0], new ImmutableFieldReference(
                        field.group(1), field.group(2), field.group(3)
                    )) != null) {
                throw new IllegalArgumentException("Invalid or duplicate field alias: " + line);
            }
        }
        var rewriting = new DexRewriter(new RewriterModule() {
            @Override
            public Rewriter<String> getTypeRewriter(Rewriters rewriters) {
                return new TypeRewriter() {
                    @Override
                    protected String rewriteUnwrappedType(String type) {
                        return stagedTypes.getOrDefault(type, type);
                    }
                };
            }

            @Override
            public Rewriter<MethodReference> getMethodReferenceRewriter(Rewriters rewriters) {
                return new MethodReferenceRewriter(rewriters) {
                    @Override
                    public MethodReference rewrite(MethodReference reference) {
                        String descriptor = reference.getDefiningClass() + "->" + reference.getName()
                            + "(" + String.join("", reference.getParameterTypes()) + ")" + reference.getReturnType();
                        MethodReference mapped = stagedMethods.get(descriptor);
                        return mapped == null ? super.rewrite(reference) : mapped;
                    }
                };
            }

            @Override
            public Rewriter<FieldReference> getFieldReferenceRewriter(Rewriters rewriters) {
                return new FieldReferenceRewriter(rewriters) {
                    @Override
                    public FieldReference rewrite(FieldReference reference) {
                        String descriptor = reference.getDefiningClass() + "->" + reference.getName()
                            + ":" + reference.getType();
                        FieldReference mapped = stagedFields.get(descriptor);
                        return mapped == null ? super.rewrite(reference) : mapped;
                    }
                };
            }
        });
        var pool = new DexPool(Opcodes.forApi(26));
        renderer.values().forEach(cls -> pool.internClass(rewriting.getClassDefRewriter().rewrite(
            cls.getType().equals("Lel5;") ? verticalPrimitives(cls) : cls
        )));
        Path shimDir = companionFiles.resolve("renderer-shims");
        Path shimDex = Files.createTempFile("ironfox-renderer-shims", ".dex");
        try {
            var options = new SmaliOptions();
            options.apiLevel = 26;
            options.outputDexFile = shimDex.toString();
            if (!Smali.assemble(options, shimDir.toString())) {
                throw new IllegalArgumentException("Could not assemble stock renderer shims");
            }
            try (var input = new BufferedInputStream(Files.newInputStream(shimDex))) {
                var dex = DexBackedDexFile.fromInputStream(null, input);
                for (var cls : dex.getClasses()) {
                    if (!cls.getType().startsWith(NAMESPACE)) {
                        throw new IllegalArgumentException("Unexpected renderer shim: " + cls.getType());
                    }
                    pool.internClass(cls);
                }
            }
        } finally {
            Files.deleteIfExists(shimDex);
        }
        var store = new FileDataStore(output.toFile());
        try {
            pool.writeTo(store);
        } finally {
            store.close();
        }
        stagedTypes.forEach((original, staged) -> System.out.println(original + " -> " + staged));
    }

    private static MethodReference parseMethod(String value) {
        var method = METHOD.matcher(value);
        if (!method.matches()) throw new IllegalArgumentException("Invalid method descriptor: " + value);
        var params = new ArrayList<String>();
        var parameter = PARAMETER.matcher(method.group(3));
        int offset = 0;
        while (parameter.find()) {
            if (offset != parameter.start()) throw new IllegalArgumentException("Invalid parameters: " + value);
            params.add(parameter.group());
            offset = parameter.end();
        }
        if (offset != method.group(3).length()
                || !(method.group(4).equals("V") || PARAMETER.matcher(method.group(4)).matches())) {
            throw new IllegalArgumentException("Invalid method descriptor: " + value);
        }
        return new ImmutableMethodReference(method.group(1), method.group(2), params, method.group(4));
    }

    private static ClassDef verticalPrimitives(ClassDef cls) {
        var names = Set.of("e", "j", "k", "m");
        var filtered = new ArrayList<Method>();
        for (Method method : cls.getMethods()) {
            if (names.contains(method.getName())) filtered.add(method);
        }
        if (filtered.size() != names.size()) {
            throw new IllegalArgumentException("Expected four vertical gesture methods");
        }
        return new ImmutableClassDef(
            cls.getType(), cls.getAccessFlags(), cls.getSuperclass(), cls.getInterfaces(),
            cls.getSourceFile(), cls.getAnnotations(), List.of(), filtered
        );
    }
}
