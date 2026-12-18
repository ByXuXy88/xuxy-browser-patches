.class public final Lapp/template/extension/ironfoxlab/DragDelta;
.super Ljava/lang/Object;
.implements Ln87;

.field private final drag:Loae;
.field private final threshold:F
.field private final offset:Lhwb;

.method public constructor <init>(Loae;FLhwb;)V
    .locals 0
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lapp/template/extension/ironfoxlab/DragDelta;->drag:Loae;
    iput p2, p0, Lapp/template/extension/ironfoxlab/DragDelta;->threshold:F
    iput-object p3, p0, Lapp/template/extension/ironfoxlab/DragDelta;->offset:Lhwb;
    return-void
.end method

.method public invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .locals 3
    check-cast p1, Lhdd;
    invoke-virtual {p1}, Lhdd;->a()V

    check-cast p2, Ljava/lang/Number;
    invoke-virtual {p2}, Ljava/lang/Number;->floatValue()F
    move-result v0
    iget-object v1, p0, Lapp/template/extension/ironfoxlab/DragDelta;->drag:Loae;
    iget v2, v1, Loae;->s:F
    add-float/2addr v0, v2
    iput v0, v1, Loae;->s:F

    iget v1, p0, Lapp/template/extension/ironfoxlab/DragDelta;->threshold:F
    const/high16 v2, -0x40000000    # -2.0f
    mul-float/2addr v1, v2
    invoke-static {v0, v1}, Ljava/lang/Math;->max(FF)F
    move-result v0
    const/4 v2, 0x0
    invoke-static {v0, v2}, Ljava/lang/Math;->min(FF)F
    move-result v0
    iget-object v1, p0, Lapp/template/extension/ironfoxlab/DragDelta;->offset:Lhwb;
    invoke-interface {v1, v0}, Lhwb;->q(F)V
    sget-object v0, Lili;->a:Lili;
    return-object v0
.end method
