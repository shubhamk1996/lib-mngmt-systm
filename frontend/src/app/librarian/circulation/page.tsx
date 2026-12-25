import { IssueForm } from "@/features/circulation/IssueForm";
import { TransactionRecords } from "@/features/circulation/TransactionRecords";

export default function CirculationPage() {
  return (
    <>
      <IssueForm />
      <TransactionRecords />
    </>
  );
}
