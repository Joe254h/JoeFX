"""Handover archives must not distribute developer environments."""
from tools.package_source import source_files


def test_source_archive_excludes_optional_tooling_environment(tmp_path):
    (tmp_path / 'app.py').write_text('# public source', encoding='utf-8')
    private = tmp_path / '.tooling-venv' / 'Lib' / 'site-packages'
    private.mkdir(parents=True)
    (private / 'private_provider_config.py').write_text('PRIVATE', encoding='utf-8')
    assert [path.relative_to(tmp_path).as_posix() for path in source_files(tmp_path)] == ['app.py']
