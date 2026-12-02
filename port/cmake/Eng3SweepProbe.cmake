# Seeded sweeps and neutral password runs use this companion diagnostic. Audit real sources
# first, then arm the same fail-on-entry and guarded data observers as ENG1.
set(eng3_build "${CMAKE_CURRENT_BINARY_DIR}/eng3-sweep")
set(eng3_materializer "${CMAKE_CURRENT_LIST_DIR}/eng3_sources.py")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${eng3_materializer}" "${HERCULES_ROOT}/config/eng3/sources.json"
    "${HERCULES_ROOT}/src/title/u0c1f0.c" "${HERCULES_ROOT}/src/eng3/actor_handlers.c")
set(eng3_materializer_args "${HERCULES_ROOT}" "${eng3_build}")
set(HERCULES_ENG3_PROBE_OVERLAY "" CACHE FILEPATH "Optional separate reviewed ENG3 diagnostic source manifest")
if(HERCULES_ENG3_PROBE_OVERLAY)
    list(APPEND eng3_materializer_args --probe-overlay "${HERCULES_ENG3_PROBE_OVERLAY}")
elseif(HERCULES_ENG1_PROBE_OVERLAY)
    list(APPEND eng3_materializer_args --probe-overlay "${HERCULES_ENG1_PROBE_OVERLAY}")
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${eng3_materializer}" ${eng3_materializer_args}
    COMMAND_ERROR_IS_FATAL ANY)
include("${eng3_build}/sources.cmake")

add_library(hercules_eng3_sweep_objects OBJECT EXCLUDE_FROM_ALL ${eng3_sources})
target_compile_options(hercules_eng3_sweep_objects PRIVATE "/FI${CMAKE_CURRENT_SOURCE_DIR}/compat/n2/forced.h")
target_include_directories(hercules_eng3_sweep_objects PRIVATE
    ${eng3_overlay_includes} "${HERCULES_ROOT}/src/title" "${HERCULES_ROOT}/src/eng3")
add_library(hercules_eng3_sweep_archive STATIC EXCLUDE_FROM_ALL $<TARGET_OBJECTS:hercules_eng3_sweep_objects>)
set(eng3_exports "${eng3_build}/exports.def")
file(CONFIGURE OUTPUT "${eng3_exports}" CONTENT "EXPORTS\n    PC_DLLEngineMain @1\n" @ONLY)
add_library(hercules_eng3_sweep_link_audit MODULE EXCLUDE_FROM_ALL
    $<TARGET_OBJECTS:hercules_eng3_sweep_objects> "${eng3_exports}")
set_target_properties(hercules_eng3_sweep_link_audit PROPERTIES LINKER_LANGUAGE CXX)
target_link_options(hercules_eng3_sweep_link_audit PRIVATE /OPT:NOREF /INCREMENTAL:NO)

set(eng3_gaps "${eng3_build}/$<CONFIG>")
set(eng3_gap_obj "${eng3_gaps}/eng1_gaps.obj")
set(HERCULES_ENG3_SWEEP_BINDINGS "" CACHE FILEPATH "Optional independently verified ENG3 diagnostic aliases")
set(eng3_probe_options)
if(HERCULES_ENG3_SWEEP_BINDINGS)
    list(APPEND eng3_probe_options --bindings "${HERCULES_ENG3_SWEEP_BINDINGS}")
    diagnostic_alias_options("${HERCULES_ENG3_SWEEP_BINDINGS}" eng3_alias_options)
endif()
add_custom_command(OUTPUT "${eng3_gap_obj}" "${eng3_gaps}/eng1_gaps.inc"
    BYPRODUCTS "${eng3_gaps}/eng1_gaps.s" "${eng3_gaps}/eng1_gap_inventory.json"
    COMMAND Python3::Interpreter -B "${CMAKE_CURRENT_SOURCE_DIR}/instrumentation/eng1_gap_object.py"
        "$<TARGET_FILE:hercules_eng3_sweep_archive>" "${HERCULES_ENG3_SWEEP_LINK_LOG}"
        "${eng3_gaps}" "${HERCULES_ENG1_GAP_ASSEMBLER}" ${eng3_probe_options}
    DEPENDS hercules_eng3_sweep_archive "${HERCULES_ENG3_SWEEP_LINK_LOG}"
        ${HERCULES_ENG3_SWEEP_BINDINGS} "${CMAKE_CURRENT_SOURCE_DIR}/instrumentation/eng1_gap_object.py"
    VERBATIM)
set_source_files_properties("${eng3_gap_obj}" PROPERTIES EXTERNAL_OBJECT TRUE)
set_source_files_properties("${eng3_gaps}/eng1_gaps.inc" PROPERTIES HEADER_FILE_ONLY TRUE)
add_library(hercules_eng3_diagnostic MODULE EXCLUDE_FROM_ALL
    "${eng3_gap_obj}" "${eng3_gaps}/eng1_gaps.inc" instrumentation/eng1_diag_traps.c "${eng3_exports}")
set_target_properties(hercules_eng3_diagnostic PROPERTIES LINKER_LANGUAGE CXX)
target_include_directories(hercules_eng3_diagnostic PRIVATE "${eng3_gaps}")
target_compile_definitions(hercules_eng3_diagnostic PRIVATE HERCULES_ENG3_DIAGNOSTIC=1)
target_link_libraries(hercules_eng3_diagnostic PRIVATE "$<LINK_LIBRARY:WHOLE_ARCHIVE,hercules_eng3_sweep_archive>" dbghelp)
target_link_options(hercules_eng3_diagnostic PRIVATE /OPT:NOREF /INCREMENTAL:NO /SAFESEH:NO /DEBUG:FULL ${eng3_alias_options})
