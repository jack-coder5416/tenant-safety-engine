import { Spin } from 'antd'

export const PageLoader = ({ label = 'Loading workspace' }: { label?: string }) => (
  <div className="flex min-h-screen items-center justify-center bg-slate-50">
    <div className="flex flex-col items-center gap-4 text-slate-500">
      <Spin size="large" tip={label} />
    </div>
  </div>
)
