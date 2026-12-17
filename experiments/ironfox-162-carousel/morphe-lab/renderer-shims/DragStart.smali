.class public final Lapp/template/extension/ironfoxlab/DragStart;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function1;

.field public final x:Ljava/lang/Object;

.method public constructor <init>(Ljava/lang/Object;B)V
    .locals 0
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lapp/template/extension/ironfoxlab/DragStart;->x:Ljava/lang/Object;
    return-void
.end method

.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 2
    iget-object v0, p0, Lapp/template/extension/ironfoxlab/DragStart;->x:Ljava/lang/Object;
    check-cast v0, Loae;
    const/4 v1, 0x0
    iput v1, v0, Loae;->s:F
    sget-object v0, Lili;->a:Lili;
    return-object v0
.end method
