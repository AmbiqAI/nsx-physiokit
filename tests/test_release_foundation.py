"""Host-side contract tests for the nsx-physiokit v0.1.0 release foundation.

These run on a bare ``python3`` with no NSX, CMake, or Arm toolchain. Toolchain
compilation and real symbol extraction live in ``compile_symbol_smoke.sh``,
which CI runs when the ``helia-dsp`` and CMSIS Core include roots are available.
"""

from __future__ import annotations

import io
import re
import subprocess
import tarfile
import unittest
from pathlib import Path

import public_api
from public_api import (
    NON_FUNCTIONAL_API,
    ROOT,
    declared_functions,
    defined_functions,
    function_body,
    metadata_version,
    release_version,
    strip_comments,
)

HELIA_DSP_PIN = "07a11b73f1181201edcaee9c9453b51dfecf4dcc"
LEGACY_PIN = "b6eaf54fe186671e40cb3294131c52842dd64746"


class ReleaseMetadataTests(unittest.TestCase):
    def test_version_surfaces_are_coherent_semver(self) -> None:
        version = release_version()
        self.assertRegex(version, r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
        self.assertEqual(version, metadata_version())
        cmake = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
        self.assertIn(f"project(nsx_physiokit VERSION {version} LANGUAGES C)", cmake)
        self.assertIn(f"## [{version}]", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_release_foundation_files_exist(self) -> None:
        for name in (
            "CATALOG.md",
            "CHANGELOG.md",
            "LICENSE",
            "NOTICE",
            "OWNERS.md",
            "PROVENANCE.md",
            "RELEASE.md",
            "version.txt",
            "docs/api-status.md",
            "docs/compatibility.md",
        ):
            self.assertTrue((ROOT / name).is_file(), name)
        self.assertIn("BSD 3-Clause License", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_provenance_records_exact_lineage_and_dependency_pin(self) -> None:
        provenance = (ROOT / "PROVENANCE.md").read_text(encoding="utf-8")
        self.assertIn("AmbiqAI/ns-physiokit", provenance)
        self.assertIn(LEGACY_PIN, provenance)
        self.assertIn("AmbiqAI/helia-dsp", provenance)
        self.assertIn(HELIA_DSP_PIN, provenance)
        self.assertIn("3a26f4c1f83adcca88b8fdaeb0e7e1c34afae1d2", provenance)

    def test_cmsis_dsp_is_consumed_not_vendored(self) -> None:
        tracked = subprocess.check_output(
            ["git", "ls-files"], cwd=ROOT, text=True
        ).splitlines()
        vendored = [
            path
            for path in tracked
            if Path(path).name.startswith("arm_")
            or re.match(r"(?i)^(CMSIS|Ne10|ComputeLibrary)/", path)
        ]
        self.assertEqual(vendored, [], f"CMSIS-DSP payload must not be vendored: {vendored}")
        notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
        self.assertIn("not vendored", notice.lower().replace("not vendored", "not vendored"))
        self.assertIn("helia-dsp", notice)

    def test_metadata_declares_license_and_only_direct_dependency(self) -> None:
        metadata = (ROOT / "nsx-module.yaml").read_text(encoding="utf-8")
        self.assertIn("BSD-3-Clause", metadata)
        required = re.search(r"(?ms)^depends:\n  required:\n(.*?)^  optional:", metadata)
        assert required is not None
        self.assertEqual(
            re.findall(r"^\s+-\s+(\S+)", required.group(1), re.M), ["helia-dsp"]
        )


class CMakeContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cmake = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
        # CMake comments legitimately mention project(); only count real calls.
        self.code = re.sub(r"(?m)#.*$", "", self.cmake)

    def test_project_is_guarded_to_standalone_configuration(self) -> None:
        guard = self.code.index("if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)")
        project = self.code.index("project(nsx_physiokit")
        closing = self.code.index("endif()", guard)
        self.assertLess(guard, project, "project() must sit inside the standalone guard")
        self.assertLess(project, closing, "project() must sit inside the standalone guard")
        self.assertEqual(
            len(re.findall(r"(?m)^\s*project\s*\(", self.code)),
            1,
            "exactly one project() call is expected",
        )

    def test_nested_path_reads_the_version_source_of_truth(self) -> None:
        self.assertIn('file(STRINGS "${CMAKE_CURRENT_LIST_DIR}/version.txt"', self.cmake)
        self.assertIn('set(NSX_PHYSIOKIT_VERSION "${NSX_PHYSIOKIT_VERSION}" PARENT_SCOPE)', self.cmake)

    def test_target_contract_is_preserved(self) -> None:
        self.assertIn("add_library(nsx_physiokit STATIC", self.cmake)
        self.assertIn("add_library(nsx::physiokit ALIAS nsx_physiokit)", self.cmake)
        self.assertIn("EXPORT_NAME physiokit", self.cmake)
        self.assertIn("nsx::helia_dsp", self.cmake)
        self.assertIn("target_compile_features(nsx_physiokit PUBLIC c_std_11)", self.cmake)
        sources = re.findall(r"\$\{CMAKE_CURRENT_LIST_DIR\}/src/(pk_\w+\.c)", self.cmake)
        self.assertEqual(
            sorted(sources), sorted(path.name for path in (ROOT / "src").glob("*.c"))
        )


class PublicSymbolSurfaceTests(unittest.TestCase):
    def test_no_function_is_exported_without_a_declaration(self) -> None:
        leaked = sorted(set(defined_functions()) - declared_functions())
        self.assertEqual(leaked, [], f"undeclared exported symbols: {leaked}")

    def test_fft_helper_is_declared_and_exported(self) -> None:
        self.assertIn(
            "pk_compute_fft_f32",
            (ROOT / "includes-api/pk_transform.h").read_text(encoding="utf-8"),
        )
        self.assertEqual(defined_functions().get("pk_compute_fft_f32"), "pk_transform.c")

    def test_superseded_blackman_helper_has_internal_linkage(self) -> None:
        self.assertNotIn("pk_blackman_coefs_f32", defined_functions())
        source = strip_comments((ROOT / "src/pk_filter.c").read_text(encoding="utf-8"))
        self.assertRegex(source, r"static\s+uint32_t\s*\n?\s*pk_blackman_coefs_f32")
        for header in (ROOT / "includes-api").glob("*.h"):
            self.assertNotIn("pk_blackman_coefs_f32", header.read_text(encoding="utf-8"))

    def test_no_public_identifier_was_dropped(self) -> None:
        """Every header-declared pk_* entry point still has a definition."""
        defined = set(defined_functions())
        declared = {
            name
            for name in declared_functions()
            if name.startswith(("pk_", "print_array_"))
            or name in {"rescale_signal_f32", "cosine_similarity_f32"}
        }
        missing = sorted(declared - defined)
        self.assertEqual(missing, [], f"declared but undefined: {missing}")


class NonFunctionalApiTests(unittest.TestCase):
    """The four v0.1.0 stubs are a documented contract, not an accident."""

    def test_each_stub_returns_one_and_writes_nothing(self) -> None:
        for name, source in NON_FUNCTIONAL_API.items():
            with self.subTest(name=name):
                body = strip_comments(function_body(source, name))
                statements = [
                    line.strip()
                    for line in body.splitlines()
                    if line.strip()
                ]
                self.assertEqual(
                    statements[-1],
                    "return 1;",
                    f"{name} must return 1 in v0.1.0",
                )
                for statement in statements[:-1]:
                    self.assertRegex(
                        statement,
                        r"^\(void\)\w+;$",
                        f"{name} must not perform work in v0.1.0: {statement!r}",
                    )

    def test_each_stub_is_still_declared_publicly(self) -> None:
        declared = declared_functions()
        for name in NON_FUNCTIONAL_API:
            with self.subTest(name=name):
                self.assertIn(name, declared)
                self.assertIn(name, defined_functions())

    def test_each_stub_is_documented_as_not_implemented(self) -> None:
        status = (ROOT / "docs/api-status.md").read_text(encoding="utf-8")
        headers = {
            path.name: path.read_text(encoding="utf-8")
            for path in (ROOT / "includes-api").glob("*.h")
        }
        for name in NON_FUNCTIONAL_API:
            with self.subTest(name=name):
                self.assertIn(name, status)
                declaring = [text for text in headers.values() if name in text]
                self.assertTrue(declaring, f"{name} is not declared in any header")
                for text in declaring:
                    block = text[: text.index(name)]
                    self.assertIn(
                        "Not implemented in v0.1.0",
                        block.rsplit("/**", 1)[-1],
                        f"{name} lacks the not-implemented note on its declaration",
                    )


class LoggingContractTests(unittest.TestCase):
    def test_sink_threading_and_init_contract_is_documented(self) -> None:
        header = (ROOT / "includes-api/pk_utils.h").read_text(encoding="utf-8")
        # Slice at the declaration itself, not at the first mention inside the
        # doc block, so the whole doc comment is covered.
        declaration = re.search(r"(?m)^void\s*\npk_set_log_sink\s*\(", header)
        self.assertIsNotNone(declaration, "pk_set_log_sink declaration not found")
        assert declaration is not None
        # Collapse Doxygen line prefixes and wrapping so phrases can be matched
        # regardless of where the comment happens to wrap.
        contract = re.sub(r"\s*\n\s*\*\s*", " ", header[: declaration.start()])
        contract = re.sub(r"\s+", " ", contract)
        for phrase in (
            "process-wide",
            "zero initialized",
            "not thread safe or interrupt safe",
            "copies the sink struct",
            "must outlive the registration",
        ):
            self.assertIn(phrase, contract, phrase)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Initialization and threading contract", readme)

    def test_sink_state_is_static_and_zero_initialized(self) -> None:
        source = strip_comments((ROOT / "src/pk_utils.c").read_text(encoding="utf-8"))
        self.assertRegex(source, r"static\s+pk_log_sink_t\s+s_log_sink\s*;")
        self.assertNotIn("pk_log_sink_t s_log_sink =", source)


class SourceHygieneTests(unittest.TestCase):
    def test_qrs_mask_loop_has_no_signed_unsigned_comparison(self) -> None:
        source = (ROOT / "src/pk_ecg.c").read_text(encoding="utf-8")
        self.assertIn("for (size_t j = (size_t)m; j < (size_t)n; j++)", source)
        self.assertNotIn("for (size_t j = m; j < n; j++)", source)

    def test_sources_do_not_include_neuralspot_harness(self) -> None:
        for path in list((ROOT / "src").glob("*.c")) + list((ROOT / "includes-api").glob("*.h")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("ns_ambiqsuite_harness.h", text, path.name)
            self.assertNotIn("nsx_core.h", text, path.name)


class ReleaseAutomationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.release = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")

    def test_workflow_actions_are_pinned_to_commit_shas(self) -> None:
        for name, workflow in (("ci", self.ci), ("release", self.release)):
            with self.subTest(workflow=name):
                uses = re.findall(r"uses:\s*(\S+)", workflow)
                self.assertTrue(uses)
                for reference in uses:
                    self.assertRegex(reference, r"@[0-9a-f]{40}$", reference)

    def test_release_creates_an_immutable_annotated_tag_with_checksum(self) -> None:
        self.assertIn("git tag -a", self.release)
        self.assertIn("retry_existing_tag", self.release)
        self.assertIn('default: false', self.release)
        self.assertIn("Refusing to reuse existing immutable tag", self.release)
        self.assertIn('git cat-file -t "refs/tags/${tag}"', self.release)
        self.assertIn('git rev-parse "refs/tags/${tag}^{commit}"', self.release)
        self.assertIn("git merge-base --is-ancestor", self.release)
        self.assertIn('git show "${release_sha}:version.txt"', self.release)
        self.assertIn("EXPECTED_TAG_OBJECT", self.release)
        self.assertIn("git archive --format=tar.gz", self.release)
        self.assertIn("sha256sum", self.release)
        self.assertIn("sha256sum --check", self.release)
        self.assertIn("gh release upload", self.release)
        self.assertIn("--clobber", self.release)
        self.assertIn("workflow_dispatch", self.release)
        self.assertNotIn("git tag -f", self.release)
        self.assertNotIn("push --force", self.release)
        self.assertNotIn("git push origin --delete", self.release)

    def test_retry_preserves_existing_release_notes_and_avoids_pipelines(self) -> None:
        self.assertIn("--notes-file RELEASE.md", self.release)
        self.assertIn("jq -r .tag_name", self.release)
        self.assertIn("jq -r .draft", self.release)
        self.assertIn("Create or reuse release without changing notes", self.release)
        self.assertIn("tar -tzf \"$archive\" > archive.list", self.release)
        self.assertNotRegex(self.release, r"git archive[\s\S]{0,300}\|")

    def test_release_validates_every_version_surface(self) -> None:
        self.assertIn("version.txt", self.release)
        self.assertIn("nsx-module.yaml", self.release)
        self.assertIn("CMakeLists.txt", self.release)

    def test_release_requires_reproducible_hosted_qualification(self) -> None:
        for job in (
            "Host release-foundation contracts",
            "Public CMSIS API compile and symbol smoke (host)",
            "Public CMSIS API compile and symbol smoke (arm-none-eabi-gcc)",
            "CMake standalone and nested semantics",
        ):
            self.assertIn(job, self.release)

        self.assertIn("repository: ARM-software/CMSIS-DSP", self.ci)
        self.assertIn("e366b0761557f07c759c9e238a44b3b10bb1914b", self.ci)
        self.assertIn("repository: ARM-software/CMSIS_6", self.ci)
        self.assertIn("6f0a58d01aa9bd2feba212097f9afe7acd991d52", self.ci)
        self.assertIn("libnewlib-arm-none-eabi", self.ci)
        self.assertIn("__GNUC_PYTHON__", self.ci)
        self.assertIn(
            "__GNUC_PYTHON__",
            (ROOT / "tests/compile_symbol_smoke.sh").read_text(),
        )
        self.assertNotIn("NSX_PHYSIOKIT_COMPILE_SMOKE", self.ci)

    def test_workflows_request_least_privilege(self) -> None:
        self.assertIn("permissions:\n  contents: read", self.ci)
        self.assertIn("contents: write", self.release)

    def test_source_archive_carries_the_release_contract(self) -> None:
        tracked = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=ROOT, text=True
        ).splitlines()
        required = {"LICENSE", "NOTICE", "PROVENANCE.md", "CHANGELOG.md", "version.txt"}
        if not required.issubset(tracked):
            self.skipTest("release foundation is not committed yet")
        archive = subprocess.check_output(
            ["git", "archive", "--format=tar", "HEAD"], cwd=ROOT
        )
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
            names = {member.name for member in tar.getmembers()}
        self.assertTrue(required.issubset(names), required - names)
        self.assertFalse([name for name in names if name.startswith(".git/")])


class TestHelperTests(unittest.TestCase):
    """The symbol contract is only as good as the parser behind it."""

    def test_parser_classifies_both_definition_styles(self) -> None:
        defined = defined_functions()
        # Return type on its own line.
        self.assertEqual(defined.get("pk_mean_f32"), "pk_math.c")
        # Return type on the same line as the name.
        self.assertEqual(defined.get("pk_blackman_window_f32"), "pk_filter.c")
        # Brace on the same line as the parameter list.
        self.assertEqual(
            defined.get("pk_hrv_compute_time_metrics_from_rr_intervals"), "pk_hrv.c"
        )
        # Internal linkage is excluded.
        self.assertNotIn("pk_blackman_coefs_f32", defined)

    def test_non_functional_api_table_matches_reality(self) -> None:
        for name, source in NON_FUNCTIONAL_API.items():
            with self.subTest(name=name):
                self.assertTrue(source.is_file())
                self.assertEqual(defined_functions().get(name), source.name)

    def test_definition_scanner_ignores_literal_braces(self) -> None:
        source = 'const char *message = "not a } definition";\nint real_api(void) { return 0; }'

        stripped = public_api._strip_literals(source)

        self.assertNotIn("}", stripped.splitlines()[0])
        self.assertIn("int real_api(void) { return 0; }", stripped)

    def test_definition_scanner_ignores_preprocessor_directives(self) -> None:
        candidate = "#if FEATURE\nint hidden(void)\n#endif\nint real_api(void)"

        stripped = public_api._strip_directives(candidate)

        self.assertNotIn("#", stripped)
        self.assertIn("int hidden(void)", stripped)
        self.assertIn("int real_api(void)", stripped)

    def test_module_root_resolves_to_the_repository(self) -> None:
        self.assertTrue((public_api.ROOT / "nsx-module.yaml").is_file())


if __name__ == "__main__":
    unittest.main()
