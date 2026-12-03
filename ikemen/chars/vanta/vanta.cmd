; ===========================================================================
;  VANTA — команды ввода и State -1 (диспетчер переходов).
;  Кнопки: x/y/z — руки (лёгкая/тяжёлая/супер), a/b/c — ноги.
;  Приёмы: QCF + x/y — «Копьё Пустоты», QCF + z — супер «Обнуление поля».
; ===========================================================================

; ------------------------------- КОМАНДЫ ---------------------------------
[Command]
name = "holdfwd"
command = /$F
time = 1

[Command]
name = "holdback"
command = /$B
time = 1

[Command]
name = "holdup"
command = /$U
time = 1

[Command]
name = "holddown"
command = /$D
time = 1

[Command]
name = "x"
command = x
time = 1

[Command]
name = "y"
command = y
time = 1

[Command]
name = "z"
command = z
time = 1

[Command]
name = "a"
command = a
time = 1

[Command]
name = "b"
command = b
time = 1

[Command]
name = "c"
command = c
time = 1

[Command]
name = "QCF_x"
command = ~D, DF, F, x
time = 16

[Command]
name = "QCF_y"
command = ~D, DF, F, y
time = 16

[Command]
name = "QCF_z"
command = ~D, DF, F, z
time = 16

[Command]
name = "QCF_a"
command = ~D, DF, F, a
time = 16

[Command]
name = "QCF_b"
command = ~D, DF, F, b
time = 16

; ------------------------------ STATE -1 ---------------------------------
[Statedef -1]

; ------------------------------ СУПЕР ------------------------------------
[State -1, Null Collapse]
type = ChangeState
triggerall = command = "QCF_z"
triggerall = power >= 1000
triggerall = statetype != A
trigger1 = ctrl
value = 1100

; ---------------------------- СПЕЦПРИЁМ ----------------------------------
[State -1, Void Lance]
type = ChangeState
triggerall = command = "QCF_x" || command = "QCF_y" || command = "QCF_a" || command = "QCF_b"
triggerall = statetype != A
trigger1 = ctrl
value = 1000

; ------------------------------ НОРМАЛЫ ----------------------------------
[State -1, Light Punch]
type = ChangeState
triggerall = command = "x"
triggerall = statetype != A
trigger1 = ctrl
value = 200

[State -1, Heavy Punch]
type = ChangeState
triggerall = command = "y"
triggerall = statetype != A
trigger1 = ctrl
value = 210

[State -1, Light Kick]
type = ChangeState
triggerall = command = "a"
triggerall = statetype != A
trigger1 = ctrl
value = 220

[State -1, Heavy Kick]
type = ChangeState
triggerall = command = "b" || command = "c"
triggerall = statetype != A
trigger1 = ctrl
value = 230
