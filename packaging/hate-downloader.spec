Name:           hate-downloader
Version:        0.1.0
Release:        1%{?dist}
Summary:        Search, analyze and download public media via yt-dlp

License:        MIT
URL:            https://github.com/hatemecha/hate-downloader
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  python3-devel
BuildRequires:  python3-pip
BuildRequires:  python3-setuptools
BuildRequires:  python3-wheel
BuildRequires:  pyproject-rpm-macros

Requires:       python3-pyside6
Requires:       yt-dlp >= 2026.08.19
Requires:       python3-httpx
Requires:       python3-beautifulsoup4
Requires:       python3-pydantic
Requires:       python3-platformdirs
Requires:       python3-lxml
Recommends:      ffmpeg
Recommends:      deno

%description
Hate Downloader is a desktop app for searching, analyzing, and downloading
public media with yt-dlp. It supports YouTube, Internet Archive, and web
search, with a download queue and optional FFmpeg/Deno helpers.

%prep
%autosetup -n %{name}-%{version}

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l app

# Map PyPI names in METADATA to what Fedora actually Provides.
for meta in %{buildroot}%{python3_sitelib}/hate_downloader-*.dist-info/METADATA; do
  sed -i \
    -e 's/^Requires-Dist: PySide6-Essentials.*/Requires-Dist: PySide6/' \
    -e 's/^Requires-Dist: yt-dlp\[default\].*/Requires-Dist: yt-dlp/' \
    "$meta"
done

install -D -m 644 packaging/hate-downloader.desktop \
    %{buildroot}%{_datadir}/applications/%{name}.desktop
install -D -m 644 app/assets/icons/icon.png \
    %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/%{name}.png

%files -f %{pyproject_files}
%doc README.md CHANGELOG.md THIRD_PARTY.md
%{_bindir}/hate-downloader
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/512x512/apps/%{name}.png

%changelog
* Tue Dec 01 2026 hatemecha <hatemecha@users.noreply.github.com> - 0.1.0-1
- Initial Fedora package for 0.1.0-alpha
