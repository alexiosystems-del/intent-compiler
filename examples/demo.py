"""Demo de punta a punta con la API real de Claude.

Necesita ANTHROPIC_API_KEY seteada en el entorno. Cada corrida de este
script hace una llamada real a Claude Haiku (Capa 1) -- tiene costo, aunque
bajo, así que no corre solo por importar el paquete.

Uso:
    python examples/demo.py
"""
from __future__ import annotations
from intent_compiler import IntentCompiler, TargetSystem

EJEMPLOS = [
    ("haceme un video vendiendo mi taller mecánico, el mes que viene abro una sucursal nueva", TargetSystem.JARBI),
    ("quiero que el bot le cobre menos tiempo a la gente que pregunta por precios", TargetSystem.ALEXIO),
    ("necesito una página para mi local de ropa", TargetSystem.VIBECLOUD),
]


def main() -> None:
    compiler = IntentCompiler()
    for raw_input, target in EJEMPLOS:
        print(f"\n=== {target.value} ===")
        print(f"input crudo: {raw_input}")
        compiled, gate = compiler.compile(raw_input, target)
        if not gate.ok:
            print(f"BLOQUEADO -- pregunta de vuelta al cliente: {gate.clarifying_question}")
            continue
        print(f"system_prompt:\n{compiled.system_prompt}\n")
        print(f"user_prompt:\n{compiled.user_prompt}")


if __name__ == "__main__":
    main()
