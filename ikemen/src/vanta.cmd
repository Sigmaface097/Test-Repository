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

; a+b+c — показать/обновить панель MOVELIST (см. [Statedef -3] в vanta.st).
[Command]
name = "movelist"
command = a+b+c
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
; Здесь два независимых набора правил:
;   * AILevel > 0  — поведение процессора (режим наблюдения, CPU-бой);
;   * AILevel = 0  — управление живым игроком.
; Разделение обязательно: иначе ИИ и игрок мешают друг другу.

; ============================ ИИ (WATCH/CPU) ==============================
; Решения принимаются только из «спокойных» состояний (стойка, присед,
; сближение) — так получается ровный ритм атак, а не спам каждый тик.

[State -1, AI Guard]
type = ChangeState
triggerall = AILevel > 0
triggerall = statetype != A
triggerall = stateno = 0 || stateno = 11 || stateno = 20
triggerall = inguarddist
trigger1 = Random < 60 + 40 * AILevel
value = 5100

[State -1, AI Super]
type = ChangeState
triggerall = AILevel > 0
triggerall = statetype != A
triggerall = stateno = 0 || stateno = 11 || stateno = 1050
triggerall = power >= 1000
triggerall = p2bodydist X > -90 && p2bodydist X < 150
trigger1 = Random < 3 + 2 * AILevel
value = 1100

[State -1, AI Void Lance]
type = ChangeState
triggerall = AILevel > 0
triggerall = statetype != A
triggerall = stateno = 0 || stateno = 11 || stateno = 1050
triggerall = p2bodydist X > 55 && p2bodydist X < 200
trigger1 = Random < 5 + 3 * AILevel
value = 1000

[State -1, AI Heavy Blade]
type = ChangeState
triggerall = AILevel > 0
triggerall = statetype != A
triggerall = stateno = 0 || stateno = 11 || stateno = 1050
triggerall = p2bodydist X > -58 && p2bodydist X < 58
triggerall = p2bodydist Y > -45 && p2bodydist Y < 45
trigger1 = Random < 8 + 4 * AILevel
value = 210

[State -1, AI Light Blade]
type = ChangeState
triggerall = AILevel > 0
triggerall = statetype != A
triggerall = stateno = 0 || stateno = 11 || stateno = 1050
triggerall = p2bodydist X > -62 && p2bodydist X < 62
trigger1 = Random < 10 + 5 * AILevel
value = 200

[State -1, AI Kick]
type = ChangeState
triggerall = AILevel > 0
triggerall = statetype != A
triggerall = stateno = 0 || stateno = 11 || stateno = 1050
triggerall = p2bodydist X > -66 && p2bodydist X < 66
trigger1 = Random < 8 + 4 * AILevel
value = 230

[State -1, AI Close In]
type = ChangeState
triggerall = AILevel > 0
triggerall = statetype != A
triggerall = stateno = 0 || stateno = 11
trigger1 = p2bodydist X < -70 || p2bodydist X > 70
value = 1050

[State -1, AI Recover]
type = ChangeState
triggerall = AILevel > 0
triggerall = stateno = 1050
trigger1 = p2bodydist X > -40 && p2bodydist X < 40 && Random < 10
value = 0

; ============================ ЖИВОЙ ИГРОК ================================

; ------------------------------ СУПЕР ------------------------------------
[State -1, Null Collapse]
type = ChangeState
triggerall = AILevel = 0
triggerall = command = "QCF_z"
triggerall = power >= 1000
triggerall = statetype != A
trigger1 = ctrl
value = 1100

; ---------------------------- СПЕЦПРИЁМ ----------------------------------
[State -1, Void Lance]
type = ChangeState
triggerall = AILevel = 0
triggerall = command = "QCF_x" || command = "QCF_y" || command = "QCF_a" || command = "QCF_b"
triggerall = statetype != A
trigger1 = ctrl
value = 1000

; ------------------------------ НОРМАЛЫ ----------------------------------
[State -1, Light Punch]
type = ChangeState
triggerall = AILevel = 0
triggerall = command = "x"
triggerall = statetype != A
trigger1 = ctrl
value = 200

[State -1, Heavy Punch]
type = ChangeState
triggerall = AILevel = 0
triggerall = command = "y"
triggerall = statetype != A
trigger1 = ctrl
value = 210

[State -1, Light Kick]
type = ChangeState
triggerall = AILevel = 0
triggerall = command = "a"
triggerall = !command = "movelist"
triggerall = statetype != A
trigger1 = ctrl
value = 220

[State -1, Heavy Kick]
type = ChangeState
triggerall = AILevel = 0
triggerall = command = "b" || command = "c"
triggerall = !command = "movelist"
triggerall = statetype != A
trigger1 = ctrl
value = 230
