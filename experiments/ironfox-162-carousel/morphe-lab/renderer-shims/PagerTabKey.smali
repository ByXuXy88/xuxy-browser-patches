.class public final Lapp/template/extension/ironfoxlab/PagerTabKey;
.super Ljava/lang/Object;
.implements Lkotlin/jvm/functions/Function1;

.field private final tabs:Ljava/util/List;

.method public constructor <init>(Ljava/lang/Object;B)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    check-cast p1, Ljava/util/List;
    iput-object p1, p0, Lapp/template/extension/ironfoxlab/PagerTabKey;->tabs:Ljava/util/List;
    return-void
.end method

.method public final invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 2

    iget-object v0, p0, Lapp/template/extension/ironfoxlab/PagerTabKey;->tabs:Ljava/util/List;
    check-cast p1, Ljava/lang/Number;
    invoke-virtual {p1}, Ljava/lang/Number;->intValue()I
    move-result v1
    invoke-interface {v0, v1}, Ljava/util/List;->get(I)Ljava/lang/Object;
    move-result-object v0
    check-cast v0, Lorg/mozilla/fenix/tabstray/data/TabsTrayItem$Tab;
    invoke-virtual {v0}, Lorg/mozilla/fenix/tabstray/data/TabsTrayItem$Tab;->getId()Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method
