.class public final Lapp/template/extension/ironfoxlab/TabLayoutBridge;
.super Ljava/lang/Object;

.method public static tryRender(Ljava/util/List;ZZZZILorg/mozilla/fenix/tabstray/redux/state/TabsTrayState$Mode;ZLme9;Lcrb;ZLjava/lang/Integer;Lorg/mozilla/fenix/tabstray/redux/state/TabsTrayState$DragProcessingState;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Ly77;Ly77;Lyx2;Lgrc;FLy77;Ljava/lang/String;Ly77;Lof3;IIII)Z
    .locals 11

    if-eqz p1, :native
    if-nez p3, :native

    move-object/from16 v0, p6
    instance-of v0, v0, Lorg/mozilla/fenix/tabstray/redux/state/TabsTrayState$Mode$Normal;
    if-eqz v0, :native

    move-object/from16 v0, p23
    if-nez v0, :native
    if-eqz p0, :native

    invoke-interface {p0}, Ljava/util/List;->isEmpty()Z
    move-result v0
    if-nez v0, :native

    sget-object v0, Lapp/template/extension/ironfoxlab/ShowNativeGrid;->state:Lhwb;
    invoke-interface {v0}, Lhwb;->c()F
    move-result v0
    const/4 v1, 0x0
    cmpl-float v0, v0, v1
    if-nez v0, :native

    new-instance v0, Ljava/util/ArrayList;
    invoke-direct {v0, p0}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V
    invoke-virtual {v0}, Ljava/util/ArrayList;->iterator()Ljava/util/Iterator;
    move-result-object v1

    :check_next
    invoke-interface {v1}, Ljava/util/Iterator;->hasNext()Z
    move-result v2
    if-eqz v2, :render

    invoke-interface {v1}, Ljava/util/Iterator;->next()Ljava/lang/Object;
    move-result-object v2
    instance-of v2, v2, Lorg/mozilla/fenix/tabstray/data/TabsTrayItem$Tab;
    if-eqz v2, :native
    goto :check_next

    :render
    move/from16 v1, p5
    move-object/from16 v2, p9
    if-nez v2, :modifier_ready
    sget-object v2, Lcrb$a;->s:Lcrb$a;

    :modifier_ready
    move-object/from16 v3, p13
    move-object/from16 v4, p14
    move-object/from16 v5, p15
    sget-object v6, Lapp/template/extension/ironfoxlab/ShowNativeGrid;->INSTANCE:Lapp/template/extension/ironfoxlab/ShowNativeGrid;
    move-object/from16 v7, p11
    move-object/from16 v8, p26
    move-object/from16 v9, p29
    const/4 v10, 0x0
    invoke-static/range {v0 .. v10}, Lapp/template/extension/ironfoxlab/TabCarouselKt;->TabCarousel(Ljava/util/ArrayList;ILcrb;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Ly77;Ljava/lang/Integer;Ly77;Lof3;I)V

    const/4 v0, 0x1
    return v0

    :native
    const/4 v0, 0x0
    return v0
.end method
