package Pump {
    requirement def <'PR-1'> MinFlow {
        doc /* The pump delivers at least 40 litres a minute. */
    }
    part def FuelPump;
    part pump : FuelPump;
    satisfy MinFlow by pump;
    verification def FlowBench {
        objective { verify MinFlow; }
    }
}
