import { backendUrl, domain } from "./const";
import { getPapers } from "./utils";
import { ApiResponse, Paper } from "@/types/paper";

export default async function sitemap() {
  // 获取所有文章数据
  const responses: ApiResponse = await getPapers(1, 1000);

  // 生成文章页面的 URL 项
  const paper_pages = responses.data.map((paper: Paper) => ({
    url: `${domain}/paper/${paper.id}`,
    lastModified: new Date(paper.create_time).toISOString(),
    changeFrequency: "daily",
    priority: 0.8,
  }));

  // 添加主页
  const routes = {
    url: domain,
    lastModified: new Date().toISOString(),
    changeFrequency: "weekly",
    priority: 1,
  };

  return [routes, ...paper_pages];
}
