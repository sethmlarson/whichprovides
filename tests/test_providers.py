import pytest

import whichprovides


def test_provider_order():
    package_providers = whichprovides._package_providers()
    assert (
        len(package_providers) == 0
        or package_providers[-1] == whichprovides.AptFilePackageProvider
    )


@pytest.mark.parametrize(
    ["who_owns", "package_name", "package_version"],
    [
        ("bash-5.2.26-r0", "bash", "5.2.26-r0"),
        ("krb5-libs-1.21.3-r0", "krb5-libs", "1.21.3-r0"),
        ("keyutils-libs-1.6.3-r4", "keyutils-libs", "1.6.3-r4"),
        ("py3-setuptools-80.9.0-r0", "py3-setuptools", "80.9.0-r0"),
        ("libstdc++-14.2.0-r6", "libstdc++", "14.2.0-r6"),
        ("tzdata-2025b-r0", "tzdata", "2025b-r0"),
    ],
)
def test_apk_package_name_and_version(
    monkeypatch, who_owns, package_name, package_version
):
    provider = whichprovides.ApkPackageProvider
    monkeypatch.setattr(provider, "which", classmethod(lambda cls, bin: "/sbin/apk"))
    monkeypatch.setattr(provider, "distro", staticmethod(lambda: "alpine"))

    def check_output(argv, **kwargs):
        assert argv == ["/sbin/apk", "info", "--who-owns", "/usr/lib/libfoo.so"]
        return f"/usr/lib/libfoo.so is owned by {who_owns}\n".encode()

    monkeypatch.setattr(whichprovides.subprocess, "check_output", check_output)

    provided_by = provider.whichprovides1("/usr/lib/libfoo.so")
    assert provided_by.package_name == package_name
    assert provided_by.package_version == package_version
