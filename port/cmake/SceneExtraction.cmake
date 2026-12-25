# Probe-only L2 extraction. Accessors are separate objects; optional, guarded
# source notifications are enabled only in a private ENG1 projection archive.
function(hercules_scene_engine target)
    target_sources(${target} PRIVATE "${HERCULES_ROOT}/port/scene/eng3_access.c")
endfunction()

function(hercules_scene_eng1 target)
    target_sources(${target} PRIVATE "${HERCULES_ROOT}/port/scene/eng1_access.c")
    if(HERCULES_BUILD_SCENE_NOTIFICATIONS)
        # A separate projection archive keeps the ordinary engine objects free
        # of notices even when both normal and enhanced targets share a build.
        target_compile_definitions(${probe_archive}_objects PRIVATE HERCULES_SCENE_NOTIFICATIONS=1)
        # The ledger-selected shared sprite TU must keep its historical
        # include closure unchanged. Supply the single typed notification
        # interface only to this modern enhanced projection, never VC5 or
        # the ordinary engine objects. Sites remain guarded in canonical C.
        if(MSVC)
            target_compile_options(${probe_archive}_objects PRIVATE "/FI${HERCULES_ROOT}/src/shared/scene_notify.h")
        else()
            target_compile_options(${probe_archive}_objects PRIVATE -include "${HERCULES_ROOT}/src/shared/scene_notify.h")
        endif()
        target_compile_definitions(${target} PRIVATE HERCULES_SCENE_NOTIFICATIONS=1)
        target_sources(${target} PRIVATE "${HERCULES_ROOT}/port/scene/eng1_notify.c")
        target_compile_definitions(hercules_eng1_probe_link_audit PRIVATE HERCULES_SCENE_NOTIFICATIONS=1)
        target_sources(hercules_eng1_probe_link_audit PRIVATE "${HERCULES_ROOT}/port/scene/eng1_notify.c")
    endif()
endfunction()

function(hercules_scene_probe target)
    # Keep one selected canonical archive_read body. The probe-local object
    # binds only its CRT fread edge; the ordinary archive member stays
    # unselected in this EXE and is still used by the normal release host.
    set(archive_read_view "${CMAKE_CURRENT_BINARY_DIR}/scene/scene_archive_read.c")
    add_custom_command(OUTPUT "${archive_read_view}"
        COMMAND Python3::Interpreter -B "${HERCULES_ROOT}/port/scene/archive_view.py"
            "${CMAKE_CURRENT_BINARY_DIR}/compat/u04e10_archive.c" "${archive_read_view}"
        DEPENDS "${CMAKE_CURRENT_BINARY_DIR}/compat/u04e10_archive.c" "${HERCULES_ROOT}/port/scene/archive_view.py"
        VERBATIM)
    target_sources(${target} PRIVATE "${archive_read_view}")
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
        "${HERCULES_ROOT}/port/scene/eng1_extract.c" "${HERCULES_ROOT}/port/scene/notify_host.c"
        "${HERCULES_ROOT}/port/scene/coverage.c")
    target_sources(${target} PRIVATE "${HERCULES_ROOT}/port/scene/eng1_objects.c")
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
    target_compile_definitions(${target} PRIVATE HERCULES_SCENE_EXTRACTION=1 HERCULES_SCENE_NOTIFICATIONS=1)
endfunction()
