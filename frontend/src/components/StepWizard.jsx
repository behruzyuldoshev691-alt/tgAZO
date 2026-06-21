const STEPS = [
  { id: 1, text: "Login" },
  { id: 2, text: "Chatlar" },
  { id: 3, text: "Manba" },
  { id: 4, text: "Maqsad" },
  { id: 5, text: "Start" },
];

export default function StepWizard({ current }) {
  return (
    <div className="stepper">
      {STEPS.map((s) => {
        const state = s.id < current ? "done" : s.id === current ? "active" : "";
        return (
          <div className={`step ${state}`} key={s.id}>
            <span className="dot">{s.id < current ? "✓" : s.id}</span>
            <span className="text">{s.text}</span>
          </div>
        );
      })}
    </div>
  );
}
