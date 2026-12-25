import { Inbox } from 'lucide-react'

type EmptyStateProps = {
  title: string
  description: string
  action?: React.ReactNode
}

export const EmptyState = ({ title, description, action }: EmptyStateProps) => (
  <div className="surface-card flex min-h-64 flex-col items-center justify-center px-6 py-12 text-center">
    <Inbox className="mb-4 text-3xl text-slate-300" />
    <h3 className="m-0 text-base font-semibold text-slate-700">{title}</h3>
    <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">{description}</p>
    {action ? <div className="mt-5">{action}</div> : null}
  </div>
)
