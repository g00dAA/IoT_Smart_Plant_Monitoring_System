# -*- coding: utf-8 -*-

import itertools
import pandas as pd

WaterLevel = {"0-599", "600-1024"}
C1 = "0-599" #<600
Firebase_ready = {"0", "1"}
signupok = {"0", "1"}
getString = {"0", "1"}
SoilMoistureSensor = {"0-749", "750-1024"}
C2 = "0-749" #<750
TemperatureSensor = {"0-29", "30-50"}
C3 = "0-29" #<30
userInput = {"0", "1"}

# define the ranges for each variable
ranges = [WaterLevel, Firebase_ready, signupok, getString, SoilMoistureSensor,
          TemperatureSensor, userInput]

# generate all possible test cases
TestCases = list(itertools.product(*ranges))

# adding output variables to test cases
TestCases = [{"WaterLevel":testCase[0],
              "Firebase_ready":testCase[1],
              "signupok":testCase[2],
              "getString":testCase[3],
              "SoilMoistureSensor":testCase[4],
              "TemperatureSensor":testCase[5],
              "userInput":testCase[6],
              "MasterControlSignal":testCase[0] == C1,
              "Decision1":testCase[4] != C2,
              "Decision2":testCase[5] != C3,
              "ManualControl":testCase[1] == "1" and testCase[2] == "1" and testCase[3] == "1" and testCase[6] == "1" and testCase[0] == C1,
              "SlaveControlSignal":testCase[4] != C2 or testCase[5] != C3 or (testCase[1] == "1" and testCase[2] == "1" and testCase[3] == "1" and testCase[6] == "1" and testCase[0] == C1),
              "PumpStatus":(testCase[0] == C1) and ((testCase[4] != C2 or testCase[5] != C3 or (testCase[1] == "1" and testCase[2] == "1" and testCase[3] == "1" and testCase[6] == "1")) == True)} for testCase in TestCases]

# convert True/False to 1/0
for i, testCase in enumerate(TestCases):
    for key in testCase:
        if type(testCase[key]) == bool:
            testCase[key] = int(testCase[key])
    print(i+1, testCase)

df = pd.DataFrame(TestCases)

df.to_csv("output.csv", index = False)
