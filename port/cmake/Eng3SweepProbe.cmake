# Source-built ENG3 with the same verified data bridge as ENG1.
include_guard(DIRECTORY)
option(HERCULES_ENG3_SECTION_IMAGE "Use checked build-time original ENG3 data" ON)
set(HERCULES_ENG3_ORIGINAL_ROOT "${HERCULES_ROOT}" CACHE PATH "Read-only ENG3 oracle checkout")
set(HERCULES_ENG3_SWEEP_LINK_LOG "" CACHE FILEPATH "Fresh duplicate-free ENG3 MSVC link inventory")
set(HERCULES_ENG3_GAP_ASSEMBLER "C:/msys64/mingw32/bin/as.exe" CACHE FILEPATH "GNU i386 COFF assembler")
set(eng3_build "${CMAKE_CURRENT_BINARY_DIR}/eng3-sweep")
set(eng3_materializer "${CMAKE_CURRENT_LIST_DIR}/eng3_sources.py")
set(eng3_generator "${HERCULES_ROOT}/scripts/eng1_section_image.py")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${eng3_materializer}" "${eng3_generator}" "${HERCULES_ROOT}/recovery.json"
    "${HERCULES_ROOT}/config/eng3/sources.json" "${HERCULES_ROOT}/config/eng3/section_image.json"
    "${HERCULES_ROOT}/config/eng3/data_bridge_guards.json"
    "${HERCULES_ROOT}/config/eng3/section_image_projection.json")
set(eng3_materializer_args "${HERCULES_ROOT}" "${eng3_build}")
set(eng3_probe_options)
if(HERCULES_ENG3_SECTION_IMAGE)
    if(HERCULES_ENG3_PROBE_OVERLAY OR HERCULES_ENG3_SWEEP_BINDINGS)
        message(FATAL_ERROR "The ENG3 verified bridge requires the canonical selection and empty diagnostic overrides.")
    endif()
    list(APPEND eng3_materializer_args --section-image)
    list(APPEND eng3_probe_options --require-data-rvas)
    if(MINGW)
        list(APPEND eng3_materializer_args --mingw)
    endif()
    execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${eng3_generator}" --module eng3
        --root "${HERCULES_ROOT}" --output "${eng3_build}/section-image"
        --original-root "${HERCULES_ENG3_ORIGINAL_ROOT}" COMMAND_ERROR_IS_FATAL ANY)
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
        "${HERCULES_ENG3_ORIGINAL_ROOT}/assets/pc/HERCULES/ENG3.DLL")
else()
    set(HERCULES_ENG3_PROBE_OVERLAY "" CACHE FILEPATH "Optional reviewed ENG3 diagnostic source manifest")
    if(HERCULES_ENG3_PROBE_OVERLAY)
        list(APPEND eng3_materializer_args --probe-overlay "${HERCULES_ENG3_PROBE_OVERLAY}")
    endif()
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${eng3_materializer}" ${eng3_materializer_args}
    COMMAND_ERROR_IS_FATAL ANY)
include("${eng3_build}/sources.cmake")
if(HERCULES_ENG3_SECTION_IMAGE)
    list(APPEND eng3_sources "${eng3_build}/section-image/section_traps.c")
endif()
add_library(hercules_eng3_sweep_objects OBJECT EXCLUDE_FROM_ALL ${eng3_sources})
target_include_directories(hercules_eng3_sweep_objects PRIVATE
    ${eng3_overlay_includes} "${HERCULES_ROOT}/src/title" "${HERCULES_ROOT}/src/eng3"
    "${HERCULES_ROOT}/src/shared")
if(MSVC)
    target_compile_options(hercules_eng3_sweep_objects PRIVATE
        "/FI${CMAKE_CURRENT_SOURCE_DIR}/compat/n2/forced.h")
    if(HERCULES_ENG3_SECTION_IMAGE)
        target_compile_options(hercules_eng3_sweep_objects PRIVATE /Gw "/FI${eng3_build}/aliases.h")
    endif()
else()
    target_compile_options(hercules_eng3_sweep_objects PRIVATE
        "SHELL:-include \"${eng3_build}/aliases.h\""
        "$<$<COMPILE_LANGUAGE:C>:SHELL:-include \"${CMAKE_CURRENT_SOURCE_DIR}/compat/n2/forced_c.h\">"
        "$<$<COMPILE_LANGUAGE:CXX>:SHELL:-include \"${CMAKE_CURRENT_SOURCE_DIR}/compat/n2/forced_cpp.h\">"
        -fwrapv -fno-strict-aliasing -fsigned-char -fdata-sections
        "$<$<COMPILE_LANGUAGE:C>:-fcommon;-Wno-error=int-conversion;-Wno-error=incompatible-pointer-types;-Wno-error=implicit-function-declaration>"
        "$<$<COMPILE_LANGUAGE:CXX>:-fpermissive>")
endif()
add_library(hercules_eng3_sweep_archive STATIC EXCLUDE_FROM_ALL $<TARGET_OBJECTS:hercules_eng3_sweep_objects>)
if(HERCULES_ENG3_SECTION_IMAGE)
    file(GENERATE OUTPUT "${eng3_build}/section-image/objects-$<CONFIG>.txt"
        CONTENT "$<JOIN:$<TARGET_OBJECTS:hercules_eng3_sweep_objects>,\n>\n")
    add_custom_command(TARGET hercules_eng3_sweep_archive POST_BUILD
        COMMAND Python3::Interpreter -B "${eng3_generator}" --module eng3
            --root "${HERCULES_ROOT}" --output "${eng3_build}/section-image"
            --original-root "${HERCULES_ENG3_ORIGINAL_ROOT}"
            --archive "$<TARGET_FILE:hercules_eng3_sweep_archive>" --librarian "${CMAKE_AR}"
            --object-list "${eng3_build}/section-image/objects-$<CONFIG>.txt" VERBATIM)
endif()
set(eng3_exports "${eng3_build}/exports.def")
file(CONFIGURE OUTPUT "${eng3_exports}" CONTENT "EXPORTS\n    PC_DLLEngineMain @1\n" @ONLY)
# MSBuild skips Link for a module containing only a .def and archive dependencies.
# An empty compiler unit makes this audit an actual DLL link (no provider code).
file(CONFIGURE OUTPUT "${eng3_build}/link_audit.c" CONTENT "typedef int Eng3LinkAuditTranslationUnit;\n")
add_library(hercules_eng3_sweep_link_audit MODULE EXCLUDE_FROM_ALL
    "${eng3_build}/link_audit.c" "${eng3_exports}")
set_target_properties(hercules_eng3_sweep_link_audit PROPERTIES LINKER_LANGUAGE CXX)
target_link_libraries(hercules_eng3_sweep_link_audit PRIVATE "$<LINK_LIBRARY:WHOLE_ARCHIVE,hercules_eng3_sweep_archive>")
set(eng3_gaps "${eng3_build}/$<CONFIG>")
set(eng3_gap_obj "${eng3_gaps}/eng1_gaps.obj")
set(eng3_gap_sources)
if(NOT HERCULES_ENG3_SECTION_IMAGE)
add_custom_command(OUTPUT "${eng3_gap_obj}" "${eng3_gaps}/eng1_gaps.inc"
    BYPRODUCTS "${eng3_gaps}/eng1_gaps.s" "${eng3_gaps}/eng1_gap_inventory.json"
    COMMAND Python3::Interpreter -B "${CMAKE_CURRENT_SOURCE_DIR}/instrumentation/eng1_gap_object.py"
        "$<TARGET_FILE:hercules_eng3_sweep_archive>" "${HERCULES_ENG3_SWEEP_LINK_LOG}"
        "${eng3_gaps}" "${HERCULES_ENG3_GAP_ASSEMBLER}" ${eng3_probe_options}
    DEPENDS hercules_eng3_sweep_archive "${HERCULES_ENG3_SWEEP_LINK_LOG}"
        "${CMAKE_CURRENT_SOURCE_DIR}/instrumentation/eng1_gap_object.py" VERBATIM)
set_source_files_properties("${eng3_gap_obj}" PROPERTIES EXTERNAL_OBJECT TRUE)
set_source_files_properties("${eng3_gaps}/eng1_gaps.inc" PROPERTIES HEADER_FILE_ONLY TRUE)
    set(eng3_gap_sources "${eng3_gap_obj}" "${eng3_gaps}/eng1_gaps.inc")
endif()
add_library(hercules_eng3_diagnostic MODULE EXCLUDE_FROM_ALL
    ${eng3_gap_sources} instrumentation/eng1_diag_traps.c instrumentation/source_build_marker.c "${eng3_exports}")
set_target_properties(hercules_eng3_diagnostic PROPERTIES LINKER_LANGUAGE CXX PREFIX "")
target_include_directories(hercules_eng3_diagnostic PRIVATE "${eng3_gaps}")
target_compile_definitions(hercules_eng3_diagnostic PRIVATE HERCULES_ENG3_DIAGNOSTIC=1)
if(HERCULES_ENG3_SECTION_IMAGE)
    # All source dependencies must link. The image supplies only exact-RVA
    # code traps; no link-gap object or synthetic unresolved data is permitted.
    target_compile_definitions(hercules_eng3_diagnostic PRIVATE HERCULES_NO_LINK_GAPS=1)
endif()
target_link_libraries(hercules_eng3_diagnostic PRIVATE "$<LINK_LIBRARY:WHOLE_ARCHIVE,hercules_eng3_sweep_archive>" dbghelp)
if(MSVC)
    target_link_options(hercules_eng3_sweep_link_audit PRIVATE /OPT:NOREF /INCREMENTAL:NO)
    target_link_options(hercules_eng3_diagnostic PRIVATE /OPT:NOREF /INCREMENTAL:NO /SAFESEH:NO /DEBUG:FULL /MAP)
else()
    target_link_options(hercules_eng3_sweep_link_audit PRIVATE -Wl,--no-gc-sections -static-libgcc -static-libstdc++)
    target_link_options(hercules_eng3_diagnostic PRIVATE -Wl,--no-gc-sections -static-libgcc -static-libstdc++)
endif()
