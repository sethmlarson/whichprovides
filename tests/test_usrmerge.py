import subprocess

import pytest

import whichprovides


@pytest.fixture
def fake_dpkg(monkeypatch, tmp_path):
    """Emulates `dpkg -S` on a usrmerge system: "<root>/lib" is a symlink
    to "<root>/usr/lib" and dpkg matches paths as literal strings."""
    lib = tmp_path / "usr" / "lib"
    lib.mkdir(parents=True)
    (tmp_path / "lib").symlink_to("usr/lib")
    (lib / "liblzma.so.5.2.5").touch()
    (lib / "liblzma.so.5").symlink_to("liblzma.so.5.2.5")

    registered: dict[str, str] = {}
    queried: list[str] = []

    def check_output(argv, **kwargs):
        if argv[1] == "-S":
            queried.append(argv[2])
            if argv[2] in registered:
                return f"{registered[argv[2]]}: {argv[2]}\n".encode()
            raise subprocess.CalledProcessError(1, argv)
        return b"Package: " + argv[2].encode() + b"\nVersion: 5.2.5-2\n"

    monkeypatch.setattr(whichprovides.subprocess, "check_output", check_output)
    monkeypatch.setattr(
        whichprovides.PackageProvider, "which", classmethod(lambda cls, b, **kw: b)
    )
    monkeypatch.setattr(
        whichprovides.PackageProvider, "distro", staticmethod(lambda: "debian")
    )
    monkeypatch.setattr(
        whichprovides, "_package_providers", lambda: [whichprovides.DpkgPackageProvider]
    )
    return tmp_path, registered, queried


def test_path_registered_through_symlinked_directory(fake_dpkg):
    # dpkg's database lists liblzma5 under /lib, which is a symlink to /usr/lib,
    # so only the path as given matches.
    root, registered, queried = fake_dpkg
    path = str(root / "lib" / "liblzma.so.5")
    registered[path] = "liblzma5"

    result = whichprovides.whichprovides(path)

    assert list(result) == [path]
    assert result[path].package_name == "liblzma5"


def test_resolved_path_is_preferred(fake_dpkg):
    # A symlink and its target can belong to different packages: report the
    # package that provides the file the symlink points to.
    root, registered, queried = fake_dpkg
    link = str(root / "usr" / "lib" / "liblzma.so.5")
    target = str(root / "usr" / "lib" / "liblzma.so.5.2.5")
    registered[link] = "liblzma-link"
    registered[target] = "liblzma5"

    result = whichprovides.whichprovides(link)

    assert list(result) == [link]
    assert result[link].package_name == "liblzma5"


def test_resolved_path_is_found_through_symlinked_directory(fake_dpkg):
    # The database only knows the fully resolved path.
    root, registered, queried = fake_dpkg
    path = str(root / "lib" / "liblzma.so.5")
    registered[str(root / "usr" / "lib" / "liblzma.so.5.2.5")] = "liblzma5"

    result = whichprovides.whichprovides(path)

    assert list(result) == [path]
    assert result[path].package_name == "liblzma5"


def test_provider_is_called_once(fake_dpkg, monkeypatch):
    root, registered, queried = fake_dpkg
    path = str(root / "lib" / "liblzma.so.5")
    registered[path] = "liblzma5"
    calls = []
    original = whichprovides.DpkgPackageProvider.whichprovides.__func__

    def counting(cls, filepaths):
        calls.append(set(filepaths))
        return original(cls, filepaths)

    monkeypatch.setattr(
        whichprovides.DpkgPackageProvider, "whichprovides", classmethod(counting)
    )

    whichprovides.whichprovides(path)

    assert calls == [{path, str(root / "usr" / "lib" / "liblzma.so.5.2.5")}]


def test_inputs_resolving_to_same_file_are_all_reported(fake_dpkg):
    root, registered, _ = fake_dpkg
    registered[str(root / "usr" / "lib" / "liblzma.so.5.2.5")] = "liblzma5"
    paths = [
        str(root / "lib" / "liblzma.so.5"),
        str(root / "usr" / "lib" / "liblzma.so.5"),
    ]

    result = whichprovides.whichprovides(paths)

    assert sorted(result) == sorted(paths)
    assert {p.package_name for p in result.values()} == {"liblzma5"}
