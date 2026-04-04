import pandas as pd

# Export log with these prefixes
# Only gets needed data to get CSV faster (not needed)
# FeederInputs/FeederData/statorCurrent,Intake/PivotMotorData/statorCurrent,Intake/RollerMotorData/statorCurrent,Intake/Roller2MotorData/statorCurrent,Launcher/Launcher1Data/statorCurrent,Launcher/Launcher2Data/statorCurrent,Spindexer/SpindexerMotorData/statorCurrent,Turret/TurretData/statorCurrent,Drive/Module0/DriveStatorCurrentAmps,Drive/Module0/TurnStatorCurrentAmps,Drive/Module1/DriveStatorCurrentAmps,Drive/Module1/TurnStatorCurrentAmps,Drive/Module2/DriveStatorCurrentAmps,Drive/Module2/TurnStatorCurrentAmps,Drive/Module3/DriveStatorCurrentAmps,Drive/Module3/TurnStatorCurrentAmps,SystemStats/BrownedOut,Timestamp,DriverStation/Enabled,RealOutputs/EnergyTracker/Energies/FEEDER,RealOutputs/EnergyTracker/Energies/INTAKE_PIVOT,RealOutputs/EnergyTracker/Energies/INTAKE_ROLLERS,RealOutputs/EnergyTracker/Energies/SPINDEXER,RealOutputs/EnergyTracker/Energies/LAUNCHER,RealOutputs/EnergyTracker/Energies/TURRET,RealOutputs/EnergyTracker/Energies/DRIVE_MOTORS,RealOutputs/EnergyTracker/Energies/TURN_MOTORS,RealOutputs/EnergyTracker/Total Energy

# Put path of log CSV here
csvPath = "log.csv"

desiredLog = pd.read_csv(csvPath)

# Will only record values if this function passes (currently set to if robot enabled)
def checkOnCase(index):
    return desiredLog["/DriverStation/Enabled"][index]

# Labels for motors to record current (change motors here if neccessary)
totals = {"feeder" : 0,
        "intakePivot" : 0,
        "intakeRoller1" : 0,
        "intakeRoller2" : 0,
        "launcher1" : 0,
        "launcher2" : 0,
        "spindexer" : 0,
        "turret" : 0,
        "driveModule0" : 0,
        "turnModule0" : 0,
        "driveModule1" : 0,
        "turnModule1" : 0,
        "driveModule2" : 0,
        "turnModule2" : 0,
        "driveModule3" : 0,
        "turnModule3" : 0}

averages = totals.copy()
maximums = totals.copy()
framesRunning = totals.copy()
averageWhileOn = totals.copy()

indicesRecorded = 0

# Function to determine current insights
def findAverageTotalMaxCurrent(index, desiredLog, final):
    global indicesRecorded
    global totals
    global averages
    global maximums
    global framesRunning
    global averageWhileOn

    # will only run when parsing throught the log
    if (not final):
        indicesRecorded += 1

        counter = 0
        for key in totals.keys():
            # Checks for maximums
            if (desiredLog[currentFields[counter]][index] > maximums[key]):
                maximums[key] = desiredLog[currentFields[counter]][index]

            # Adds current to totals
            totals[key] = totals[key] + desiredLog[currentFields[counter]][index]

            if (desiredLog[currentFields[counter]][index] > 0):
                framesRunning[key] = framesRunning[key] + 1
            counter += 1
    else:
        # runs once after done parsing log (calculates averages)
        for key in totals.keys():
            averages[key] = totals[key] / indicesRecorded
            averageWhileOn[key] = totals[key] / framesRunning[key]

firstBrownOut = -1
firstBrownOutCurrent = 0
brownOutAmount = 0
brownOutTimes = []
brownOutBurstCurrent = 0
brownOutBurstLength = 0
brownOutBurstAverageCurrent = 0
brownOutBurstAmount = 0
brownOutBurstInsights = {"startTime" : 0,
                         "averageCurrent" : 0,
                         "numberOfBrownouts" : 0}

# function to find brownout insights
def findBrownoutInsights(index, desiredLog, final):
    global firstBrownOut
    global firstBrownOutCurrent
    global brownOutAmount
    global brownOutTimes
    global brownOutBurstCurrent
    global brownOutBurstLength
    global brownOutBurstAverageCurrent
    global brownOutBurstAmount
    global brownOutBurstInsights

    # will only run when parsing throught the log
    if (not final):
        # Checks if browned out current periodic
        brownedOut = desiredLog["/SystemStats/BrownedOut"][index]

        if (brownedOut):
            # if browned out, adds 1 to counter, adds time to list
            brownOutAmount += 1
            brownOutTimes += [desiredLog["Timestamp"][index]]

            # records brownout if first time
            if (firstBrownOut == -1):
                firstBrownOut = desiredLog["Timestamp"][index]
                for field in currentFields:
                    firstBrownOutCurrent += desiredLog[field][index]

        # if browned out before
        if (brownOutAmount > 0):
            # if < 0.5 seconds since last brownout, adds currents to total for bursts
            if (desiredLog["Timestamp"][index] - brownOutTimes[-1] < 0.5):
                brownOutBurstLength += 1
                for field in currentFields:
                    brownOutBurstCurrent += desiredLog[field][index]

                # adds 1 to brownout total for bursts
                if (brownedOut):
                    brownOutBurstAmount += 1
            elif (brownOutBurstAmount > 0):
                # only runs once after a brownout burst ends
                # calculates brownout insights and resets values
                if (brownOutBurstInsights["numberOfBrownouts"] < brownOutBurstAmount):
                    brownOutBurstInsights["averageCurrent"] = brownOutBurstCurrent / brownOutBurstLength
                    brownOutBurstInsights["numberOfBrownouts"] = brownOutBurstAmount
                    brownOutBurstInsights["startTime"] = brownOutTimes[-brownOutBurstAmount]

                brownOutBurstCurrent = 0
                brownOutBurstLength = 0
                brownOutBurstAmount = 0

energies = totals.copy()
energies.update({"total" : 0})

# function to get total charges
def findTotalEnergies(index, desiredLog, final):
    global energies

    if (final):
        counter = 0

        for key in energies.keys():
            if (energyFields[counter] == "nan"):
                energies[key] = "N/A"
            else:
                energies[key] = desiredLog[energyFields[counter]][index]
            counter += 1

# loops through each periodic in log file, running above functions at each periodic. Runs each function once after done with final=true
def runChecks(desiredLog, programs):
    for index in range(1, len(desiredLog)):
        if (checkOnCase(index)):
            for case in range(len(programs)):
                programs[case](index, desiredLog, False)

    for case in range(len(programs)):
        programs[case](index, desiredLog, True)

# location of fields for energy tracker charges
energyFields = ["/RealOutputs/EnergyTracker/Energies/FEEDER",
                "/RealOutputs/EnergyTracker/Energies/INTAKE_PIVOT",
                "/RealOutputs/EnergyTracker/Energies/INTAKE_ROLLERS",
                "nan",
                "/RealOutputs/EnergyTracker/Energies/SPINDEXER",
                "/RealOutputs/EnergyTracker/Energies/LAUNCHER",
                "nan",
                "/RealOutputs/EnergyTracker/Energies/TURRET",
                "/RealOutputs/EnergyTracker/Energies/DRIVE_MOTORS",
                "/RealOutputs/EnergyTracker/Energies/TURN_MOTORS",
                "nan",
                "nan",
                "nan",
                "nan",
                "nan",
                "nan",
                "/RealOutputs/EnergyTracker/Total Energy"]

# location of fields of stator currents
currentFields = ["/FeederInputs/FeederData/statorCurrent",
                "/Intake/PivotMotorData/statorCurrent",
                "/Intake/RollerMotorData/statorCurrent",
                "/Intake/Roller2MotorData/statorCurrent",
                "/Launcher/Launcher1Data/statorCurrent",
                "/Launcher/Launcher2Data/statorCurrent",
                "/Spindexer/SpindexerMotorData/statorCurrent",
                "/Turret/TurretData/statorCurrent",
                "/Drive/Module0/DriveStatorCurrentAmps",
                "/Drive/Module0/TurnStatorCurrentAmps",
                "/Drive/Module1/DriveStatorCurrentAmps",
                "/Drive/Module1/TurnStatorCurrentAmps",
                "/Drive/Module2/DriveStatorCurrentAmps",
                "/Drive/Module2/TurnStatorCurrentAmps",
                "/Drive/Module3/DriveStatorCurrentAmps",
                "/Drive/Module3/TurnStatorCurrentAmps"]

# runs parcer
runChecks(desiredLog, [findAverageTotalMaxCurrent, findBrownoutInsights, findTotalEnergies])

# spreadsheet setup
spreadsheedArray = [["Current Insights:"],
                    ["Motor", "Average Current", "Average While Running", "Max Current", "Total Current", "Total Energy"]]

totalAverage = 0
totalAverageWhileOn = 0
totalTotalCurrent = 0

for motors in totals.keys():
    totalAverage += averages[motors]
    totalAverageWhileOn += averageWhileOn[motors]
    totalTotalCurrent += totals[motors]
    spreadsheedArray.append([motors, averages[motors], averageWhileOn[motors], maximums[motors], totals[motors], energies[motors]])

spreadsheedArray.append(["Total", totalAverage, totalAverageWhileOn, "N/A", totalTotalCurrent, energies["total"]])

spreadsheedArray.append([])
spreadsheedArray.append(["Brownout Insights:"])
spreadsheedArray.append(["Periodics When Browned Out", "Seconds At First Brownout", "Current At First Brownout", "Seconds At Brownout Burst", "Average Current At Brownout Burst", "Periodics In Brownout Burst When Browned Out"])
spreadsheedArray.append([brownOutAmount, firstBrownOut, firstBrownOutCurrent, brownOutBurstInsights["startTime"], brownOutBurstInsights["averageCurrent"], brownOutBurstInsights["numberOfBrownouts"]])

# Outputs CSV
outputCSV = pd.DataFrame(spreadsheedArray)
outputCSV.to_csv("Insights.csv", index=False, header=False)