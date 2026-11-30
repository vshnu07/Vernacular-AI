/** Small, original SVG artwork for educator and admin workspaces. */
export default function WorkspaceIllustration({ kind = 'teacher' }) {
  if (kind === 'admin') {
    return (
      <svg className="workspace-illustration workspace-illustration--admin" viewBox="0 0 170 100" aria-hidden="true">
        <circle cx="121" cy="47" r="37" fill="#f3eedf" />
        <rect x="15" y="67" width="140" height="20" rx="7" fill="#e9efe8" />
        <rect className="workspace-bar workspace-bar--one" x="34" y="52" width="14" height="25" rx="4" fill="#83a98b" />
        <rect className="workspace-bar workspace-bar--two" x="56" y="40" width="14" height="37" rx="4" fill="#d7b569" />
        <rect className="workspace-bar workspace-bar--three" x="78" y="30" width="14" height="47" rx="4" fill="#8393b2" />
        <path d="M123 17 143 25v19c0 15-9 25-20 31-11-6-20-16-20-31V25z" fill="#fff" stroke="#718e75" strokeWidth="3" />
        <path d="m113 43 7 7 14-16" fill="none" stroke="#568260" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
        <path className="workspace-spark" d="m26 30 3 7 7 3-7 3-3 7-3-7-7-3 7-3z" fill="#d3a950" />
        <circle cx="151" cy="25" r="3" fill="#8393b2" />
      </svg>
    )
  }

  return (
    <svg className="workspace-illustration workspace-illustration--teacher" viewBox="0 0 170 100" aria-hidden="true">
      <circle cx="114" cy="46" r="37" fill="#f6efdf" />
      <path d="M26 66c21-9 39-9 60 0v20c-21-9-39-9-60 0z" fill="#fffdf8" stroke="#9aaf96" strokeWidth="2" />
      <path d="M86 66c21-9 39-9 60 0v20c-21-9-39-9-60 0z" fill="#f9f6ec" stroke="#9aaf96" strokeWidth="2" />
      <path className="workspace-page" d="M30 63c17-7 34-7 53 0" fill="none" stroke="#d0ad66" strokeWidth="3" strokeLinecap="round" />
      <path className="workspace-page workspace-page--second" d="M90 63c17-7 34-7 53 0" fill="none" stroke="#d0ad66" strokeWidth="3" strokeLinecap="round" />
      <path d="M112 25v24m-9-9 9 9 9-9" fill="none" stroke="#628468" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M102 49h20" stroke="#628468" strokeWidth="3" strokeLinecap="round" />
      <path className="workspace-spark" d="m36 24 3 7 7 3-7 3-3 7-3-7-7-3 7-3z" fill="#d3a950" />
      <circle cx="145" cy="28" r="3" fill="#8393b2" />
    </svg>
  )
}
