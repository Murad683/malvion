rule ps_obf_example {
    strings:
        $b64 = /[A-Za-z0-9+\/]{40,}/
    condition:
        $b64
}
