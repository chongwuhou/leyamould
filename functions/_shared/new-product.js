// LEYA MOULD category editor and create-only category importer.
import {MANAGED_MODELS} from "./route-manifest.js";
import {imageKey} from "./r2-usage.js";
export const CATEGORY_OPTIONS=[
 "Water / Beverage Cap Mould","Edible Oil Cap Mould","Flip Top Caps Mould",
 "Engine Oil Cap Mould","Food Packaging Cap Mould","Medical Cap Mould",
 "Personal Care Cap Mould","Functional Cap Mould","Plastic Handle Mould"
];
export const NEW_MODEL=/^[a-z0-9][a-z0-9-]{1,63}$/;
export function normalizeNewProduct(model,content,status="draft",options={}){
 if(!NEW_MODEL.test(model)||model.includes("..")||MANAGED_MODELS.has(model))
  throw Error("New product model/slug is invalid or already exists");
 if(!content||typeof content!=="object"||Array.isArray(content))
  throw Error("Invalid product");
 const clean=(key,max=3000)=>{
  if(content[key]!==undefined&&typeof content[key]!=="string")throw Error("Invalid "+key);
  return String(content[key]||"").trim().slice(0,max+1);
 };
 const data={
  newProduct:true,factoryModel:clean("factoryModel",80),
  category:clean("category",90),name:clean("name",180),
  titleEs:clean("titleEs",180),navTitle:clean("navTitle",180),navTitleEs:clean("navTitleEs",180),
  material:clean("material",200),capacity:clean("capacity",120),
  description:clean("description",1300),descriptionEs:clean("descriptionEs",1300),
  short:clean("short",900),shortEs:clean("shortEs",900),detail:clean("detail",1300),detailEs:clean("detailEs",1300),
  meta:clean("meta",300),metaEs:clean("metaEs",300),image:clean("image",300),
  colors:clean("colors",300),packing:clean("packing",300),
  dimensions:clean("dimensions",160),unit_weight:clean("unit_weight",120),
  temperature_range:clean("temperature_range",120),retail_box_size:clean("retail_box_size",120),
  carton_quantity:clean("carton_quantity",120),carton_size:clean("carton_size",120),
  carton_gross_weight:clean("carton_gross_weight",120),catalogOunceLabel:clean("catalogOunceLabel",80),
  sourceDocument:clean("sourceDocument",180),sourcePage:clean("sourcePage",20),
  sourceSha256:clean("sourceSha256",64),sourceImageSha256:clean("sourceImageSha256",64),
  sourceNotes:clean("sourceNotes",800),qcStatus:clean("qcStatus",40),
  imageReviewStatus:clean("imageReviewStatus",40),
  seoTitle:clean("seoTitle",90),seoDescription:clean("seoDescription",240),
  seoTitleEs:clean("seoTitleEs",90),seoDescriptionEs:clean("seoDescriptionEs",240)
 };
 const categories=Array.isArray(options.categories)&&options.categories.length?options.categories:CATEGORY_OPTIONS;
 if(data.category&&!categories.includes(data.category))throw Error("Choose a valid configured mould category");
 for(const [key,max] of [
  ["factoryModel",80],["name",180],["titleEs",180],["navTitle",180],["navTitleEs",180],
  ["material",200],["capacity",120],["description",1300],["descriptionEs",1300],
  ["short",900],["shortEs",900],["detail",1300],["detailEs",1300],["meta",300],["metaEs",300],
  ["colors",300],["packing",300],["dimensions",160],["unit_weight",120],["temperature_range",120],
  ["retail_box_size",120],["carton_quantity",120],["carton_size",120],["carton_gross_weight",120],
  ["catalogOunceLabel",80],["sourceDocument",180],["sourcePage",20],["sourceSha256",64],["sourceImageSha256",64],["sourceNotes",800],
  ["qcStatus",40],["imageReviewStatus",40],["seoTitle",90],["seoDescription",240],["seoTitleEs",90],["seoDescriptionEs",240]
 ]){
  if(data[key].length>max)throw Error("Field too long: "+key);
 }
  if(data.sourcePage&&!/^\d{1,3}$/.test(data.sourcePage))throw Error("Invalid factory catalog page number");
  for(const key of ["sourceSha256","sourceImageSha256"])if(data[key]&&!/^[0-9a-f]{64}$/i.test(data[key]))throw Error("Invalid "+key);
  if(data.sourceDocument&&(!data.sourcePage||!data.sourceSha256))
   throw Error("Factory catalog products require source page and PDF SHA-256");
  if(data.image){
   const match=/^\/media\/([a-z]+)\/([a-zA-Z0-9._-]{3,140}\.(?:webp|jpg|png))$/.exec(data.image);
   if(!match||!imageKey(match[1],match[2]))throw Error("Choose an image from the LEYA R2 media library");
  }
  if(status==="published"){
   if(/pending/i.test(data.imageReviewStatus))throw Error("Review the replacement product image before publishing");
   for(const key of ["name","description","image"])
    if(data[key].length<2)throw Error("To publish, complete "+key+" with source-backed product details");
  }
 return data;
}
