.class public final Lapp/template/extension/ironfoxlab/StockTabCard;
.super Ljava/lang/Object;

# R8 removed the optional onLongClick parameter from the stock TabGridTabItem.
# This staging shim retains the common Compose masks and the native open/close callbacks.
.method public static render(Lorg/mozilla/fenix/tabstray/data/TabsTrayItem$Tab;Lisg;ZLne9;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lcrb;ILorg/mozilla/fenix/tabstray/ui/tabitems/TabsTrayItemSelectionState;ZLkotlin/jvm/functions/Function1;Ltn2;Ljava/util/List;Lof3;II)V
    .locals 15

    move-object/from16 v0, p0
    move-object/from16 v1, p1
    move/from16 v2, p2
    move-object/from16 v3, p3
    move-object/from16 v4, p4
    move-object/from16 v5, p5
    move-object/from16 v6, p6
    move/from16 v7, p7
    if-gtz v7, :thumbnail_ready
    const/16 v7, 0x32
    :thumbnail_ready
    move-object/from16 v8, p8
    move/from16 v9, p9
    move/from16 v14, p15
    and-int/lit16 v14, v14, 0x200
    if-eqz v14, :click_ready
    const/4 v9, 0x1
    :click_ready
    move-object/from16 v10, p11
    move-object/from16 v11, p12
    move-object/from16 v12, p13
    move/from16 v13, p14
    move/from16 v14, p15

    invoke-static/range {v0 .. v14}, Lorg/mozilla/fenix/tabstray/ui/tabitems/TabGridTabItemKt;->TabGridTabItem(Lorg/mozilla/fenix/tabstray/data/TabsTrayItem$Tab;Lisg;ZLne9;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function1;Lcrb;ILorg/mozilla/fenix/tabstray/ui/tabitems/TabsTrayItemSelectionState;ZLtn2;Ljava/util/List;Lof3;II)V
    return-void
.end method
