#!/bin/bash

linux_root=$1

function usage() {
	echo "usage:"
	echo "$0 <linux source tree path>"
	exit 1
}

[ -d $1 ] || usage

# save output path
dirname=$PWD
output="${dirname}/parsed_kbuild"
echo $output

pushd $1

# refreash tree
git switch master
git pull

tags=(`git tag | sort-versions`)
index=1
for tag in ${tags[@]}; do
	if [ "${tag}" = "contains" ];then
		echo "contains tag skipped"
		continue
	fi

	ver=${tag#v}
	major=${ver%%.*}
	minor=${ver#*.}
	minor=${minor%-rc*}
	minor=${minor%%.*}

	echo -ne "\r[${index}/${#tags[@]}] ${tag}"
	index=$((++index))

	output_path="${output}/${major}.${minor}/kbuild-${ver}.json"
	if [ -f ${output_path} ]; then
		echo -ne "\rSkipped ${output_path}, it is already exists."
		continue
	fi
	mkdir -p ${output}/${major}.${minor}

	git switch --detach "${tag}"
	kernelconf-parser kbuild > "${output_path}"
done

git switch master
popd

echo ""
echo "done"

