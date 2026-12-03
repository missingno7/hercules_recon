#include <windows.h>
#include "incomplete.h"

ENG3_NORETURN void __cdecl eng3_incomplete_behavior(
    unsigned long original_rva, const char *reason)
{
    DWORD arguments[2];

    OutputDebugStringA(reason);
    arguments[0] = (DWORD)original_rva;
    arguments[1] = (DWORD)reason;
    RaiseException(0xe0484733UL, EXCEPTION_NONCONTINUABLE, 2, arguments);
    ExitProcess(0xe0484733UL);
}
