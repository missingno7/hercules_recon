# Reusable opt-in L2 extraction. No source-selected engine TU is edited or
# forced-included: the accessor is a separate object on the DLL link line.
function(hercules_scene_engine target)
    target_sources(${target} PRIVATE "${HERCULES_ROOT}/port/scene/eng3_access.c")
endfunction()

function(hercules_scene_eng1 target)
    target_sources(${target} PRIVATE "${HERCULES_ROOT}/port/scene/eng1_access.c")
endfunction()

function(hercules_scene_probe target)
    # The existing completed-dispatch hooks are in port/title_host.c. Generate
    # a port-only view adding L2 calls beside L1; never edit a matched unit.
    set(view "${CMAKE_CURRENT_BINARY_DIR}/scene/title_host.c")
    add_custom_command(OUTPUT "${view}"
        COMMAND Python3::Interpreter -B "${HERCULES_ROOT}/port/scene/host_view.py"
            "${HERCULES_ROOT}/port/title_host.c" "${view}"
        DEPENDS "${HERCULES_ROOT}/port/title_host.c" "${HERCULES_ROOT}/port/scene/host_view.py"
        VERBATIM)
    get_target_property(sources ${target} SOURCES)
    list(FILTER sources EXCLUDE REGEX "(^|[/\\])title_host\\.c$")
    set_property(TARGET ${target} PROPERTY SOURCES "${sources}")
    target_sources(${target} PRIVATE "${view}"
        "${HERCULES_ROOT}/port/scene/scene.c" "${HERCULES_ROOT}/port/scene/extract.c"
        "${HERCULES_ROOT}/port/scene/capture.c" "${HERCULES_ROOT}/port/scene/dump.c"
        "${HERCULES_ROOT}/port/scene/observe.c" "${HERCULES_ROOT}/port/scene/producer.c"
        "${HERCULES_ROOT}/port/scene/eng1_extract.c")
    set(cpu_view "${CMAKE_CURRENT_BINARY_DIR}/scene/cpu_video.c")
    add_custom_command(OUTPUT "${cpu_view}"
        COMMAND Python3::Interpreter -B "${HERCULES_ROOT}/port/scene/host_view.py"
            "${HERCULES_ROOT}/port/cpu_video.c" "${cpu_view}"
        DEPENDS "${HERCULES_ROOT}/port/cpu_video.c" "${HERCULES_ROOT}/port/scene/host_view.py" VERBATIM)
    get_target_property(sources ${target} SOURCES)
    list(FILTER sources EXCLUDE REGEX "(^|[/\\])cpu_video\\.c$")
    set_property(TARGET ${target} PROPERTY SOURCES "${sources}")
    target_sources(${target} PRIVATE "${cpu_view}")
    set(asset_view "${CMAKE_CURRENT_BINARY_DIR}/scene/asset_archive.c")
    add_custom_command(OUTPUT "${asset_view}"
        COMMAND Python3::Interpreter -B "${HERCULES_ROOT}/port/scene/host_view.py"
            "${HERCULES_ROOT}/port/asset_archive.c" "${asset_view}"
        DEPENDS "${HERCULES_ROOT}/port/asset_archive.c" "${HERCULES_ROOT}/port/scene/host_view.py" VERBATIM)
    get_target_property(sources ${target} SOURCES)
    list(FILTER sources EXCLUDE REGEX "(^|[/\\])asset_archive\\.c$")
    set_property(TARGET ${target} PROPERTY SOURCES "${sources}")
    target_sources(${target} PRIVATE "${asset_view}")
    target_include_directories(${target} PRIVATE "${HERCULES_ROOT}/port")
    target_compile_definitions(${target} PRIVATE HERCULES_SCENE_EXTRACTION=1)
endfunction()
