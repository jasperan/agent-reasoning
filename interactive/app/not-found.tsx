import { BASE } from "@/explorer/media";

export default function NotFound() {
  return (
    <main className="wrap py-24">
      <h1 className="section-title">There is no page at this address</h1>
      <p className="section-lead">
        Everything is on <a className="link" href={`${BASE}/`}>the front page</a>.
      </p>
    </main>
  );
}
