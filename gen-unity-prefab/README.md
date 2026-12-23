# Unity UGUI 预制体与纹理导入

用 `$gen-unity-prefab` 把 PSD、蓝湖、Figma 或高清设计稿制作成可在目标 Canvas 下预览的页面。也可单独配置 GameRes 纹理导入。

## 从设计稿制作页面

提供设计稿、目标 Unity 工程、参考 Canvas 或现有页面，注明字体、界面状态和目标设备。

```text
用 $gen-unity-prefab 根据 Design/Shop.psd 制作商店预制体。
沿用大厅 Canvas，先做商品列表和空状态，检查手机与 iPad 的安全区及长标题。
```

先核对[输入与依赖](references/ui-input.md)，再按[制作流程](references/ui-build.md)整理共享切图、九宫格和节点。样板通过后再批量制作。交付时查看预制体、素材路径和[逐状态截图](references/ui-acceptance.md)，重点检查遮挡、拉伸及边缘裁切。

## 只处理纹理

```text
用 $gen-unity-prefab 检查 Assets/GameRes 下的纹理导入规则。
复用已有导入器，用一张图验证当前平台设置，避免全工程重导。
```

此流程无需设计稿。按[导入规范](references/texture-import-settings.md)核对 Sprite 模式、PPU、Mip Maps、最大尺寸和平台压缩。

页面交互及字段绑定可交给 [gen-unity-script](../gen-unity-script/README.md)。完整分流见 [SKILL.md](SKILL.md)。
