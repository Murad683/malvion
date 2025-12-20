rule office_macro_example {
    strings:
        $vba = /Sub|Function|CreateObject|AutoOpen/
    condition:
        $vba
}
