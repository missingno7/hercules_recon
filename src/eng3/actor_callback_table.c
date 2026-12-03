/* Native ENG3 33078: measured four-pointer prefix only. The original
 * table end/capacity is unproved; following zero bytes are not owned here.
 * Indexed cdecl readers at13c8/1408 and original HIGHLOW pointer fields
 * at3307c/33080/33084 establish these entries and their two-actor ABI. */
typedef struct DispatchActor DispatchActor;
typedef void (*ActorCallback)(DispatchActor *context, DispatchActor *actor);
extern void eng3_01260(DispatchActor *, DispatchActor *);
extern void eng3_01300(DispatchActor *, DispatchActor *);
ActorCallback g_actor_callbacks[4] = { 0, eng3_01260, eng3_01300, eng3_01300 };
