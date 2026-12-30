type GalleryMedia={id:string;path:string;alt:string};

/** Keep distinct thumbnail identities even when multiple entries share an image URL. */
export function galleryMediaState(productName:string,gallery:readonly GalleryMedia[],selectedId:string,fallbackPath:string){
 let index=gallery.findIndex(g=>g.id===selectedId&&!!g.path);
 const path=index>=0?gallery[index].path:fallbackPath;
 if(index<0&&path)index=gallery.findIndex(g=>g.path===path);
 const active=index>=0?gallery[index]:undefined;
 return {path,activeId:active?.id,alt:active?(active.alt.trim()||productName+' · Ảnh '+(index+1)):productName};
}

/** The button names an image and its position, even when authored alt text is absent or repeated. */
export function galleryThumbnailLabel(productName:string,media:GalleryMedia,index:number):string{
 return 'Xem ảnh '+(index+1)+': '+(media.alt.trim()||productName);
}
