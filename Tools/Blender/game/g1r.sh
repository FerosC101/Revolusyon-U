cd "${0:A:h}"; for n in $@; do zsh g1.sh $n > l_$n.txt 2>&1; ${PY:-python3} g1f.py tex/$n >> l_$n.txt 2>&1; done
