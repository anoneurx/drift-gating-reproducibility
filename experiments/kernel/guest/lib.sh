# Helpers sourced by job scripts. Output lines are parsed by experiments/kernel/host/vm.py.
CG=/sys/fs/cgroup/wl

mount_data() {  # $1 = ro|rw
    if [ "$1" = rw ]; then mount -t ext4 /dev/vda /data; else mount -t ext4 -o ro,noload /dev/vda /data; fi
}

lru_gen() {  # y|n, timed by wl
    wl toggle "$1"
}

make_cgroup() {  # $1 = memory.max
    echo +memory > /sys/fs/cgroup/cgroup.subtree_control
    mkdir -p $CG
    echo "$1" > $CG/memory.max
    echo "CGROUP memory.max=$(cat $CG/memory.max)"
}

in_cg() {  # run a command inside the workload cgroup
    sh -c "echo \$\$ > $CG/cgroup.procs; exec \"\$@\"" sh "$@"
}

snap() {  # $1 = label. Prints SNAP lines for vmstat, meminfo and (if present) the cgroup.
    for k in workingset_refault_file workingset_refault_anon pgscan_kswapd pgscan_direct \
             pgsteal_kswapd pgsteal_direct pgmajfault nr_file_pages nr_active_file \
             nr_inactive_file pgpgin; do
        echo "SNAP $1 vmstat $k $(awk -v k=$k '$1==k{print $2}' /proc/vmstat)"
    done
    echo "SNAP $1 meminfo Cached_kB $(awk '$1=="Cached:"{print $2}' /proc/meminfo)"
    if [ -f $CG/memory.stat ]; then
        for k in workingset_refault_file pgscan pgsteal pgmajfault file active_file inactive_file; do
            echo "SNAP $1 cg $k $(awk -v k=$k '$1==k{print $2}' $CG/memory.stat)"
        done
    fi
    echo "SNAP $1 lru_gen enabled $(cat /sys/kernel/mm/lru_gen/enabled)"
    echo "SNAP $1 time mono_s $(awk '{print $1}' /proc/uptime)"
}
