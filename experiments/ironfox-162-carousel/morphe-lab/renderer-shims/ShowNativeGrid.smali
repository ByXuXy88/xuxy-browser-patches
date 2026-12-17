.class public final Lapp/template/extension/ironfoxlab/ShowNativeGrid;
.super Ljava/lang/Object;
.implements Ly77;

# Once chosen, the native grid stays selected for the lifetime of the process.
.field static final state:Lhwb;
.field static final INSTANCE:Lapp/template/extension/ironfoxlab/ShowNativeGrid;

.method static constructor <clinit>()V
    .locals 2

    new-instance v0, Lf4g;
    const/4 v1, 0x0
    invoke-direct {v0, v1}, Lf4g;-><init>(F)V
    sput-object v0, Lapp/template/extension/ironfoxlab/ShowNativeGrid;->state:Lhwb;

    new-instance v0, Lapp/template/extension/ironfoxlab/ShowNativeGrid;
    invoke-direct {v0}, Lapp/template/extension/ironfoxlab/ShowNativeGrid;-><init>()V
    sput-object v0, Lapp/template/extension/ironfoxlab/ShowNativeGrid;->INSTANCE:Lapp/template/extension/ironfoxlab/ShowNativeGrid;
    return-void
.end method

.method private constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    return-void
.end method

.method public final invoke()Ljava/lang/Object;
    .locals 2

    sget-object v0, Lapp/template/extension/ironfoxlab/ShowNativeGrid;->state:Lhwb;
    const/high16 v1, 0x3f800000    # 1.0f
    invoke-interface {v0, v1}, Lhwb;->q(F)V
    sget-object v0, Lili;->a:Lili;
    return-object v0
.end method
