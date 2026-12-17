; Qaraqalpaq Latin (2016) — AutoHotkey v2 script, no installation of a layout needed.
; Right Alt (AltGr) + a g i n o u  ->  á ǵ ı ń ó ú   (+ Shift for capitals)
#Requires AutoHotkey v2.0
#SingleInstance Force

>!a::SendText "á"
>!+a::SendText "Á"
<^>!a::SendText "á"
<^>!+a::SendText "Á"
>!g::SendText "ǵ"
>!+g::SendText "Ǵ"
<^>!g::SendText "ǵ"
<^>!+g::SendText "Ǵ"
>!i::SendText "ı"
>!+i::SendText "Í"
<^>!i::SendText "ı"
<^>!+i::SendText "Í"
>!n::SendText "ń"
>!+n::SendText "Ń"
<^>!n::SendText "ń"
<^>!+n::SendText "Ń"
>!o::SendText "ó"
>!+o::SendText "Ó"
<^>!o::SendText "ó"
<^>!+o::SendText "Ó"
>!u::SendText "ú"
>!+u::SendText "Ú"
<^>!u::SendText "ú"
<^>!+u::SendText "Ú"
