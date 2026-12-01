/* Identified MFC 4.2 RTM runtime hooks, retained separately from its replacement
 * global allocation operators. Original EXE RVAs 0x26b81 and 0x26b89.
 * This is runtime compatibility source, not recovered first-party gameplay. */
#include <afxwin.h>
#include <afxcoll.h>
#include <afxstat_.h>

typedef char host_mfc_handler_field_028[
    (offsetof(AFX_MODULE_THREAD_STATE, m_pfnNewHandler) == 0x28) ? 1 : -1];

int AFX_CDECL AfxNewHandler(size_t)
{
    AfxThrowMemoryException();
    return 0;
}

_PNH AFXAPI AfxSetNewHandler(_PNH handler)
{
    AFX_MODULE_THREAD_STATE *state = AfxGetModuleThreadState();
    _PNH previous = state->m_pfnNewHandler;
    state->m_pfnNewHandler = handler;
    return previous;
}
