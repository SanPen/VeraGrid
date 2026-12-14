# Constant impedance load (RMS)

The **Constant impedance load** is a static RMS `LoadDevice` model whose active
and reactive powers vary with the square of terminal-voltage magnitude. It is
initialized from the solved load-flow operating point:

```text
P = P0 * (Vm / V0)^2
Q = Q0 * (Vm / V0)^2
```

`P0`, `Q0`, and `V0` retain the active power, reactive power, and voltage
magnitude at initialization. They remain event parameters, so an RMS event can
connect or disconnect the equivalent admittance by changing `P0` and `Q0`.

## Ports

- Inputs: `Vm`, `Va`.
- Outputs: `P`, `Q`.

## Intended use

Use this model for loads represented by a fixed shunt admittance, including a
balanced resistive disturbance. Do not replace it with the standard RMS
**Load** model when voltage dependence matters: the standard model maintains
constant `P` and `Q`, whereas this model follows `Vm²`.
