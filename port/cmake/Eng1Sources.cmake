set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${HERCULES_ROOT}/config/eng1/sources.json" "${HERCULES_ROOT}/recovery.json"
    "${CMAKE_CURRENT_LIST_DIR}/eng1_sources.py")
if(MINGW)
    set(eng1_source_mode --mingw)
endif()
set(eng1_materializer "${CMAKE_CURRENT_LIST_DIR}/eng1_sources.py")

function(add_eng1_projection target eng1_build)
    execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${eng1_materializer}"
        "${HERCULES_ROOT}" "${eng1_build}" ${eng1_source_mode} ${ARGN} COMMAND_ERROR_IS_FATAL ANY)
    include("${eng1_build}/sources.cmake")

    set(objects "${target}_objects")
    add_library(${objects} OBJECT EXCLUDE_FROM_ALL ${eng1_sources})
    set(eng1_compat "${CMAKE_CURRENT_SOURCE_DIR}/compat/n2")
    target_include_directories(${objects} PRIVATE
        "${HERCULES_ROOT}/src/eng1" "${HERCULES_ROOT}/src/shared")
    if(MSVC)
        target_compile_options(${objects} PRIVATE "/FI${eng1_build}/aliases.h" "/FI${eng1_compat}/forced.h")
    else()
        target_compile_options(${objects} PRIVATE
            "SHELL:-include \"${eng1_build}/aliases.h\""
            "$<$<COMPILE_LANGUAGE:C>:SHELL:-include \"${eng1_compat}/forced_c.h\">"
            "$<$<COMPILE_LANGUAGE:CXX>:SHELL:-include \"${eng1_compat}/forced_cpp.h\">"
            -fwrapv -fno-strict-aliasing -fsigned-char
            "$<$<COMPILE_LANGUAGE:C>:-fcommon;-Wno-error=int-conversion;-Wno-error=incompatible-pointer-types;-Wno-error=implicit-function-declaration>"
            "$<$<COMPILE_LANGUAGE:CXX>:-fpermissive>")
    endif()
    add_library(${target} STATIC EXCLUDE_FROM_ALL $<TARGET_OBJECTS:${objects}>)
endfunction()

add_eng1_projection(hercules_eng1 "${CMAKE_CURRENT_BINARY_DIR}/eng1-compat")
# Audit the full linked dependency graph. This DLL target is a link probe only.
add_library(hercules_eng1_link_probe MODULE EXCLUDE_FROM_ALL
    $<TARGET_OBJECTS:hercules_eng1_objects> "${HERCULES_ROOT}/src/eng1/eng1.def")
set_target_properties(hercules_eng1_link_probe PROPERTIES LINKER_LANGUAGE CXX)
if(MSVC)
    target_link_options(hercules_eng1_link_probe PRIVATE /OPT:NOREF /INCREMENTAL:NO)
else()
    target_link_options(hercules_eng1_link_probe PRIVATE -Wl,--no-gc-sections -static-libgcc -static-libstdc++)
endif()
