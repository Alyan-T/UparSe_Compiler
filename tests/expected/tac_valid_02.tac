x = 3
t1 = x > 10
ifFalse t1 goto L1
print "big"
goto L2
L1:
t2 = x > 0
ifFalse t2 goto L3
print "positive"
goto L4
L3:
print "non-positive"
L4:
L2:
t3 = x == 1
ifFalse t3 goto L6
print "one"
goto L5
L6:
t4 = x == 3
ifFalse t4 goto L7
print "three"
goto L5
goto L5
L7:
print "other"
goto L5
L8:
L5:
i = 0
L9:
t5 = i < 3
ifFalse t5 goto L11
t6 = i == 1
ifFalse t6 goto L12
goto L10
goto L13
L12:
L13:
print i
L10:
t7 = i + 1
i = t7
goto L9
L11:
j = 0
L14:
t8 = j < 2
ifFalse t8 goto L15
t9 = j + 1
j = t9
goto L14
L15:
L16:
t10 = j - 1
j = t10
L17:
t11 = j > 0
ifFalse t11 goto L18
goto L16
L18:
