goto main
square_INT:
paramDecl n
t1 = n * n
return t1
half_FLOAT:
paramDecl x
t2 = x / 2.0
return t2
main:
arr[0] = 1
arr[1] = 2
arr[2] = 3
total = 0
i = 0
L1:
t3 = i < 3
ifFalse t3 goto L3
t4 = arr[i]
t5 = total + t4
total = t5
L2:
t6 = i + 1
i = t6
goto L1
L3:
param total
t7 = call square_INT
print t7
t8 = float(total)
param t8
t9 = call half_FLOAT
print t9
