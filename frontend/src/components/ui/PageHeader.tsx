import { type ReactNode } from 'react'
import { Typography } from 'antd'

type PageHeaderProps = {
  eyebrow?: string
  title: string
  description?: string
  actions?: ReactNode
}

export const PageHeader = ({ eyebrow, title, description, actions }: PageHeaderProps) => (
  <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
    <div>
      {eyebrow ? (
        <Typography.Text className="mb-2 block text-xs font-bold uppercase tracking-[0.18em] text-brand-600">
          {eyebrow}
        </Typography.Text>
      ) : null}
      <Typography.Title level={2} className="m-0 text-2xl font-bold text-ink">
        {title}
      </Typography.Title>
      {description ? <Typography.Paragraph className="mt-2 max-w-2xl text-sm text-slate-500">{description}</Typography.Paragraph> : null}
    </div>
    {actions ? <div className="shrink-0">{actions}</div> : null}
  </div>
)
