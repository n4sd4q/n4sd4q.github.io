#!/bin/sh
# Copies the common look of the websites (this folder) into the Development folder of the packages whose repositories are next to
# this one, or of those given:   sh design/copy_to_packages.sh [PACKAGE_FOLDER ...]
# Then, in each package:         python3 Development/make_site.py
cd "$(dirname "$0")" || exit 1
[ $# -gt 0 ] || set -- ../../FunctionalDiagrams ../../FermiWick ../../Summa
for package in "$@"; do
  [ -d "$package/Development" ] || { echo "no package in $package"; continue; }
  cp family_site.py family_video.py family.css fonts.css palette.json readme_pictures.py pdf_sources.sh "$package/Development/" && echo "copied to $package/Development"
  # FunctionalDiagrams draws the pictures of its README from the figures of its showcase, the others from the code of the README; it has a check of its own
  case "$package" in *FunctionalDiagrams*) ;; *) cp readme_pictures.wl check_consistency.py "$package/Development/" ;; esac
done
