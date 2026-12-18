.class public final Lapp/template/extension/ironfoxlab/DragCancel;
.super Ljava/lang/Object;
.implements Ly77;

.field private final offset:Lhwb;

.method public constructor <init>(Ljava/lang/Object;B)V
    .locals 0
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    check-cast p1, Lhwb;
    iput-object p1, p0, Lapp/template/extension/ironfoxlab/DragCancel;->offset:Lhwb;
    return-void
.end method

.method public invoke()Ljava/lang/Object;
    .locals 2
    iget-object v0, p0, Lapp/template/extension/ironfoxlab/DragCancel;->offset:Lhwb;
    const/4 v1, 0x0
    invoke-interface {v0, v1}, Lhwb;->q(F)V
    sget-object v0, Lili;->a:Lili;
    return-object v0
.end method
