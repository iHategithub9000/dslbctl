# dslbctl  
weird dualshock lightbar controller thing for linux  
  
## supported controllers  
dualsense (havent tested)  
dualsense edge (havent tested)  
dualshock 4 v1  
dualshock 4 v2  

havent tested with bluetooth  

## commands  
`list` - lists attached controllers  
`raw <index>` - gets raw data of controller from /proc/bus/input/devices  
`sysfs <index>` - gets sysfs path of controller input device  
`setcol <r> <g> <b> <index>` - sets color of led on controller  
`getcol <index>` - gets the color of led on controller  
`settrig <trigger> <index>` - sets led trigger on light bar  
`gettrig <index>` - gets led trigger  
`triggers` - lists all triggers  
`on <index>` - turns on the lightbar  
`off <index>` - turns off the lightbar  
`state <index>` - responds with `On` when the lightbar is on and `Off` otherwise 
`exit` - exits the program

## automation i guess
you can either pipe commands into the script, or launch the script with the `socket` parameter to make a unix domain socket  
the program will output the full path of the domain socket in stdout, keep in mind it might error and send the error instead  
you can import `DSLBClient` from the dslbctl script for easier usage of the socket  
keep in mind you will not be able to connect to the socket if you are not the process which started the app  

## requirements
it only uses the python standard libraries
