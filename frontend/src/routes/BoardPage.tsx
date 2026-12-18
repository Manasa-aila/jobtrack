import { AddApplicationForm } from "../features/board/AddApplicationForm";
import { Board } from "../features/board/Board";

export function BoardPage() {
  return (
    <>
      <h1>Board</h1>
      <AddApplicationForm />
      <Board />
    </>
  );
}
