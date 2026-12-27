export default function AccuracyIndicator({ value }: { value: number }) {
  return (
    <span className="small" title="Similarity vs web sources">Accuracy: {value}%</span>
  );
}
